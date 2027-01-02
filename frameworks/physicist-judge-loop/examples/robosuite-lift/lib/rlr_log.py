"""Run a scene's `run_episode` and log the full MuJoCo state at every physics step; load logs.

The log format is described in LOG_FORMAT.md (this example's folder).  Plain numpy + mujoco only (MuJoCo-specific: a scene on
another engine needs its own logger with the same Log interface; see this example's README.md).
Timing convention (important, also documented in LOG_FORMAT.md):
  row j of a "state" array describes the state AFTER physics step j (row 0 = restored initial state);
  row j of a "step" array describes the forward dynamics evaluated AT the state of row j, with the
  control that is applied during the step j -> j+1 (contacts, forces, ctrl, qacc, solver, warnings).
  The last row has no following step: its step arrays are NaN / empty and step_valid[-1] = False.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
import zlib
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming chunks for .mjb.gz so large textured models stay well under memory caps
PHASE_NAMES = {"0": "replay", "1": "hold"}
ARRAY_UNITS = {
    "time": "s",
    "k": "step",
    "phase": "phase_id (see phase_names)",
    "control_step": "step",
    "action": "controller command",
    "controller_goal_qpos": "rad or m (see names.joint)",
    "qpos": "m, rad, or unit quaternion (see names.joint)",
    "qvel": "m/s or rad/s (see names.dof)",
    "act": "actuator state",
    "kinetic_energy": "J",
    "potential_energy": "J",
    "potential_energy_moving": "J",
    "mech_energy": "J",
    "body_xpos": "m",
    "body_xquat": "1 (unit quaternion w,x,y,z)",
    "body_xipos": "m",
    "body_vel_lin": "m/s",
    "body_vel_ang": "rad/s",
    "geom_xpos": "m",
    "geom_xmat": "1 (3x3 rotation matrix, row-major)",
    "ctrl": "actuator control",
    "qacc": "m/s^2 or rad/s^2 (see names.dof)",
    "qfrc_actuator": "N or N*m (see names.dof)",
    "qfrc_passive": "N or N*m (see names.dof)",
    "qfrc_constraint": "N or N*m (see names.dof)",
    "qfrc_bias": "N or N*m (see names.dof)",
    "actuator_force": "N or N*m (see names.actuator)",
    "actuator_velocity": "m/s or rad/s (see names.actuator)",
    "actuator_length": "m or rad (see names.actuator)",
    "actuator_power": "W",
    "actuator_work_cum": "J",
    "warning_count": "count (cumulative; see warning_names)",
    "solver_niter": "count",
    "solver_improvement": "1",
    "solver_gradient": "1",
    "energy_flag": "J",
    "step_valid": "bool",
    "nefc": "count",
    "ncon": "count",
    "contact_offset": "index",
    "contact_geom1": "geom_id (see names.geom)",
    "contact_geom2": "geom_id (see names.geom)",
    "contact_dist": "m",
    "contact_pos": "m",
    "contact_frame": "1 (3x3 contact frame, row-major)",
    "contact_friction": "1, 1, m, m, m (slide1, slide2, torsion, roll1, roll2)",
    "contact_dim": "count",
    "contact_efc_address": "index",
    "contact_exclude": "code",
    "contact_solref": "s, 1 (or -stiffness, -damping)",
    "contact_solimp": "1, 1, m, 1, 1",
    "contact_force": "N (0:3), N*m (3:6)",
    "contact_relvel": "m/s",
    "efc_offset": "index",
    "efc_type": "cnstr_id (see cnstr_names)",
    "efc_id": "index",
    "efc_pos": "m or rad",
    "efc_vel": "m/s or rad/s",
    "efc_force": "N or N*m",
    "efc_state": "code",
    "key_body_ids": "body_id (see names.body)",
    "key_geom_ids": "geom_id (see names.geom)",
}
# key bodies of the cube_lifting example scene (robosuite Lift, Panda); other scenes fall back to every body with a
# collision geom and mass (Logger.model_hook)
DEFAULT_KEY_BODIES = [
    "cube_main",
    "gripper0_right_leftfinger",
    "gripper0_right_rightfinger",
    "gripper0_right_finger_joint1_tip",
    "gripper0_right_finger_joint2_tip",
    "gripper0_right_right_gripper",
]
WARNING_NAMES = [n[len("mjWARN_") :] for n in mujoco.mjtWarning.__members__ if n != "mjNWARNING"]
CNSTR_NAMES = {int(v): n[len("mjCNSTR_") :] for n, v in mujoco.mjtConstraint.__members__.items()}
STATE_ARRAYS = (
    "time",
    "k",
    "phase",
    "control_step",
    "action",
    "controller_goal_qpos",
    "qpos",
    "qvel",
    "act",
    "kinetic_energy",
    "potential_energy",
    "potential_energy_moving",
    "mech_energy",
    "body_xpos",
    "body_xquat",
    "body_xipos",
    "body_vel_lin",
    "body_vel_ang",
    "geom_xpos",
    "geom_xmat",
)


def load_case_module(path):
    """Import a python file that exposes run_episode(seed, on_step=None, model_hook=None, ...)."""
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(f"rlr_case_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "run_episode"):
        raise SystemExit(f"{path}: no run_episode(seed, on_step=None, model_hook=None)")
    return mod


def digest_arrays(arrays: dict) -> str:
    h = hashlib.sha256()
    for name in sorted(arrays):
        a = np.ascontiguousarray(arrays[name])
        h.update(name.encode())
        h.update(str(a.dtype).encode())
        h.update(str(a.shape).encode())
        h.update(a.tobytes())
    return h.hexdigest()


def geom_char_size(m) -> np.ndarray:
    """Characteristic size of each geom: 2 * smallest half-extent of its local bounding box
    (box: smallest side, sphere: diameter, capsule/cylinder: min(diameter, length)); inf for plane/hfield."""
    out = 2.0 * np.min(m.geom_aabb[:, 3:6], axis=1)
    return np.where(np.isin(m.geom_type, [mujoco.mjtGeom.mjGEOM_PLANE, mujoco.mjtGeom.mjGEOM_HFIELD]), np.inf, out)


def driven_bodies(m) -> np.ndarray:
    """True for bodies that have an actuated joint on the chain from the world to the body (inclusive)."""
    actuated = set()
    for a in range(m.nu):
        if m.actuator_trntype[a] == mujoco.mjtTrn.mjTRN_JOINT:
            actuated.add(int(m.actuator_trnid[a, 0]))
    has = np.zeros(m.nbody, bool)
    for b in range(1, m.nbody):
        own = (
            any(j in actuated for j in range(m.body_jntadr[b], m.body_jntadr[b] + m.body_jntnum[b]))
            if m.body_jntnum[b]
            else False
        )
        has[b] = own or has[m.body_parentid[b]]
    return has


def _scalarish(v):
    if isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (np.integer, np.floating, np.bool_)):
        return v.item()
    if isinstance(v, np.ndarray) and v.size <= 16 and v.dtype.kind in "fiub":
        return v.tolist()
    if isinstance(v, (list, tuple)) and len(v) <= 16 and all(isinstance(x, (bool, int, float, str)) for x in v):
        return list(v)
    return None


def controller_info(env) -> dict:
    """Best effort: public scalar attributes of the robosuite part controllers (gains etc.)."""
    out = {}
    try:
        for ri, robot in enumerate(env.robots):
            for part, c in robot.part_controllers.items():
                d = {"class": type(c).__name__}
                for k, v in vars(c).items():
                    if k.startswith("_"):
                        continue
                    s = _scalarish(v)
                    if s is not None:
                        d[k] = s
                out[f"robot{ri}.{part}"] = d
    except Exception as e:  # not a robosuite env
        out["error"] = repr(e)
    return out


class Logger:
    """Collects the per-physics-step log; use as model_hook / on_step of run_episode."""

    def __init__(self, key_bodies=None, energy_flag=False, model_path=None) -> None:
        self.key_bodies = key_bodies
        self.energy_flag = energy_flag
        self.model_path = model_path
        self.rows = {}
        self.prev_step = {}
        self.ctrl_step = -1
        self.action = None
        self.controller = {}
        self.env = None

    # ---------------------------------------------------------------- setup
    def model_hook(self, env) -> None:
        m = env.sim.model._model
        self.env = env
        if self.model_path is not None:
            Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
            mujoco.mj_saveModel(m, str(self.model_path))
        if self.energy_flag:
            m.opt.enableflags |= int(mujoco.mjtEnableBit.mjENBL_ENERGY)
        self.m = m
        self.sh = mujoco.MjData(m)
        names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i) for i in range(m.nbody)]
        want = self.key_bodies or [n for n in DEFAULT_KEY_BODIES if n in names]
        if not want:  # generic scene: bodies that own a collision geom and have mass
            has_col = {int(m.geom_bodyid[g]) for g in range(m.ngeom) if m.geom_contype[g] or m.geom_conaffinity[g]}
            want = [names[b] for b in range(1, m.nbody) if b in has_col and m.body_mass[b] > 0][:16]
        self.kb = np.array([names.index(n) for n in want], int)
        self.kb_names = list(want)
        self.kg = np.array(
            [
                g
                for g in range(m.ngeom)
                if int(m.geom_bodyid[g]) in set(self.kb.tolist()) and (m.geom_contype[g] or m.geom_conaffinity[g])
            ],
            int,
        )
        self.static = m.body_weldid == 0
        g = np.asarray(m.opt.gravity, float)
        self.grav = g if not (m.opt.disableflags & int(mujoco.mjtDisableBit.mjDSBL_GRAVITY)) else np.zeros(3)
        self.controller = controller_info(env)
        # record the controller's high-level command (the env.step argument) for each physics step
        orig = env.step

        def step(action, *a, **kw):
            self.ctrl_step += 1
            self.action = np.asarray(action, float).copy()
            return orig(action, *a, **kw)

        env.step = step
        self.m_nu = m.nu

    # ---------------------------------------------------------------- per step
    def _add(self, name, val) -> None:
        self.rows.setdefault(name, []).append(val)

    def _goal(self):
        try:
            parts = self.env.robots[0].part_controllers
            g = [
                np.asarray(c.goal_qpos, float).ravel()
                for c in parts.values()
                if hasattr(c, "goal_qpos") and c.goal_qpos is not None
            ]
            return np.concatenate(g) if g else np.zeros(0)
        except Exception:
            return np.zeros(0)

    def on_step(self, env, k, phase) -> None:
        m, d, sh = self.m, env.sim.data._data, self.sh
        # ---- step arrays for the PREVIOUS row (stale mjData still holds the forward pass of state k-1)
        if k >= 1:
            self._step_arrays(m, d)
        # ---- state arrays for row k
        self._add("time", float(d.time))
        self._add("k", k)
        self._add("phase", 0 if phase == "replay" else 1)
        self._add("control_step", self.ctrl_step)
        nan_a = np.full_like(self.action, np.nan) if self.action is not None else np.zeros(0)
        self._add("action", self.action.copy() if (self.action is not None and k >= 1) else nan_a)
        self._add("controller_goal_qpos", self._goal())
        self._add("qpos", d.qpos.copy())
        self._add("qvel", d.qvel.copy())
        self._add("act", d.act.copy())
        sh.qpos[:] = d.qpos
        sh.qvel[:] = d.qvel
        mujoco.mj_kinematics(m, sh)
        mujoco.mj_comPos(m, sh)
        mujoco.mj_crb(m, sh)
        mujoco.mj_comVel(m, sh)
        mujoco.mj_energyPos(m, sh)
        mujoco.mj_energyVel(m, sh)
        pe, ke = float(sh.energy[0]), float(sh.energy[1])
        pe_static = float(-np.sum(m.body_mass[self.static] * (sh.xipos[self.static] @ self.grav)))
        self._add("kinetic_energy", ke)
        self._add("potential_energy", pe)
        self._add("potential_energy_moving", pe - pe_static)
        self._add("mech_energy", ke + pe - pe_static)
        kb = self.kb
        self._add("body_xpos", sh.xpos[kb].copy())
        self._add("body_xquat", sh.xquat[kb].copy())
        self._add("body_xipos", sh.xipos[kb].copy())
        res = np.zeros(6)
        vl, va = np.zeros((len(kb), 3)), np.zeros((len(kb), 3))
        for i, b in enumerate(kb):
            mujoco.mj_objectVelocity(m, sh, mujoco.mjtObj.mjOBJ_BODY, int(b), res, 0)
            va[i], vl[i] = res[:3], res[3:]
        self._add("body_vel_lin", vl)
        self._add("body_vel_ang", va)
        self._add("geom_xpos", sh.geom_xpos[self.kg].copy())
        self._add("geom_xmat", sh.geom_xmat[self.kg].copy())

    def _step_arrays(self, m, d) -> None:
        a = self._add
        a("ctrl", d.ctrl.copy())
        a("qacc", d.qacc.copy())
        a("qfrc_actuator", d.qfrc_actuator.copy())
        a("qfrc_passive", d.qfrc_passive.copy())
        a("qfrc_constraint", d.qfrc_constraint.copy())
        a("qfrc_bias", d.qfrc_bias.copy())
        a("actuator_force", d.actuator_force.copy())
        a("actuator_velocity", d.actuator_velocity.copy())
        a("actuator_length", d.actuator_length.copy())
        a("warning_count", np.array([d.warning[i].number for i in range(len(d.warning))], np.int64))
        niter = int(d.solver_niter[0])
        a("solver_niter", int(np.sum(d.solver_niter)))
        if niter > 0:
            a("solver_improvement", float(d.solver.improvement[niter - 1]))
            a("solver_gradient", float(d.solver.gradient[niter - 1]))
        else:
            a("solver_improvement", np.nan)
            a("solver_gradient", np.nan)
        if self.energy_flag:
            a("energy_flag", np.array(d.energy[:2], float))
        # efc rows
        ne = int(d.nefc)
        a("efc_n", ne)
        a("efc_type", d.efc_type[:ne].astype(np.int8))
        a("efc_id", d.efc_id[:ne].astype(np.int32))
        a("efc_pos", d.efc_pos[:ne].copy())
        a("efc_vel", d.efc_vel[:ne].copy())
        a("efc_force", d.efc_force[:ne].copy())
        a("efc_state", d.efc_state[:ne].astype(np.int8))
        # contacts
        n = int(d.ncon)
        c = d.contact
        a("contact_n", n)
        g1, g2 = c.geom1[:n].astype(np.int32), c.geom2[:n].astype(np.int32)
        frame = c.frame[:n].reshape(n, 9).copy() if n else np.zeros((0, 9))
        pos = c.pos[:n].copy() if n else np.zeros((0, 3))
        f6 = np.zeros((n, 6))
        for i in range(n):
            mujoco.mj_contactForce(m, d, i, f6[i])
        vel = np.zeros((n, 3))
        if n:
            bvel = {}
            res = np.zeros(6)
            for b in set(m.geom_bodyid[g1].tolist()) | set(m.geom_bodyid[g2].tolist()):
                mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, int(b), res, 0)
                bvel[b] = (res[:3].copy(), res[3:].copy(), d.xipos[b].copy())

            def vpt(b, p):
                w, v, x = bvel[b]
                return v + np.cross(w, p - x)

            for i in range(n):
                rel = vpt(int(m.geom_bodyid[g2[i]]), pos[i]) - vpt(int(m.geom_bodyid[g1[i]]), pos[i])
                vel[i] = frame[i].reshape(3, 3) @ rel
        a("contact_geom1", g1)
        a("contact_geom2", g2)
        a("contact_dist", c.dist[:n].copy())
        a("contact_pos", pos)
        a("contact_frame", frame)
        a("contact_friction", c.friction[:n].copy() if n else np.zeros((0, 5)))
        a("contact_dim", c.dim[:n].astype(np.int8))
        a("contact_efc_address", c.efc_address[:n].astype(np.int32))
        a("contact_exclude", c.exclude[:n].astype(np.int8))
        a("contact_solref", c.solref[:n].copy() if n else np.zeros((0, 2)))
        a("contact_solimp", c.solimp[:n].copy() if n else np.zeros((0, 5)))
        a("contact_force", f6)
        a("contact_relvel", vel)

    # ---------------------------------------------------------------- finish
    def finalize(self):
        r = self.rows
        T = len(r["time"])
        out = {}
        for name in STATE_ARRAYS:
            vals = r[name]
            if name in {"action", "controller_goal_qpos"}:  # may change length only at k=0
                w = max(len(v) for v in vals)
                vals = [np.full(w, np.nan) if len(v) != w else v for v in vals]
            out[name] = np.array(vals)
        out["k"] = out["k"].astype(np.int64)
        out["phase"] = out["phase"].astype(np.int8)
        out["control_step"] = out["control_step"].astype(np.int32)
        scalar_step = {"solver_niter": np.int32, "solver_improvement": float, "solver_gradient": float}
        fixed_step = [
            "ctrl",
            "qacc",
            "qfrc_actuator",
            "qfrc_passive",
            "qfrc_constraint",
            "qfrc_bias",
            "actuator_force",
            "actuator_velocity",
            "actuator_length",
            "warning_count",
        ]
        if self.energy_flag:
            fixed_step.append("energy_flag")
        for name in fixed_step:
            v = np.array(r[name])
            pad = np.full((1, *v.shape[1:]), 0 if v.dtype.kind in "iu" else np.nan, dtype=v.dtype)
            if name == "warning_count":
                pad = v[-1:].copy()  # cumulative counter: repeat
            out[name] = np.concatenate([v, pad])
        for name, dt in scalar_step.items():
            v = np.array(r[name], dtype=dt)
            pad = np.array([-1 if np.issubdtype(dt, np.integer) else np.nan], dtype=dt)
            out[name] = np.concatenate([v, pad])
        # CSR arrays
        for grp, cnt_name, names in (
            (
                "contact",
                "contact_n",
                [
                    "contact_geom1",
                    "contact_geom2",
                    "contact_dist",
                    "contact_pos",
                    "contact_frame",
                    "contact_friction",
                    "contact_dim",
                    "contact_efc_address",
                    "contact_exclude",
                    "contact_solref",
                    "contact_solimp",
                    "contact_force",
                    "contact_relvel",
                ],
            ),
            ("efc", "efc_n", ["efc_type", "efc_id", "efc_pos", "efc_vel", "efc_force", "efc_state"]),
        ):
            counts = np.array(r[cnt_name] + [0], np.int64)
            out[f"{grp}_offset"] = np.concatenate([[0], np.cumsum(counts)])
            for name in names:
                out[name] = np.concatenate(r[name]) if counts.sum() else np.zeros((0, *np.asarray(r[name][0]).shape[1:]))
        out["nefc"] = np.array(r["efc_n"] + [0], np.int32)
        out["ncon"] = counts_from_offset(out["contact_offset"]).astype(np.int32)
        step_valid = np.ones(T, bool)
        step_valid[-1] = False
        out["step_valid"] = step_valid
        dt = float(self.m.opt.timestep)
        power = out["actuator_force"] * out["actuator_velocity"]
        out["actuator_power"] = power
        p0 = np.nan_to_num(power, nan=0.0)
        work = np.zeros_like(p0)
        work[1:] = np.cumsum(p0[:-1] * dt, axis=0)
        out["actuator_work_cum"] = work
        out["key_body_ids"] = self.kb.astype(np.int32)
        out["key_geom_ids"] = self.kg.astype(np.int32)
        return out

    def names(self):
        m = self.m

        def nm(t, n):
            return [mujoco.mj_id2name(m, t, i) or f"{t.name}{i}" for i in range(n)]

        O = mujoco.mjtObj  # noqa: E741
        dof_name = []
        for dof in range(m.nv):
            j = int(m.dof_jntid[dof])
            dof_name.append(f"{mujoco.mj_id2name(m, O.mjOBJ_JOINT, j)}:{dof - int(m.jnt_dofadr[j])}")
        return {
            "body": nm(O.mjOBJ_BODY, m.nbody),
            "geom": nm(O.mjOBJ_GEOM, m.ngeom),
            "joint": nm(O.mjOBJ_JOINT, m.njnt),
            "actuator": nm(O.mjOBJ_ACTUATOR, m.nu),
            "camera": nm(O.mjOBJ_CAMERA, m.ncam),
            "dof": dof_name,
            "key_bodies": self.kb_names,
            "key_geoms": [mujoco.mj_id2name(m, O.mjOBJ_GEOM, int(g)) for g in self.kg],
        }


def counts_from_offset(off):
    return np.diff(off)


def compress_file(src: Path, dst: Path, level: int = 6, chunk_size: int = CHUNK_BYTES) -> None:
    """Stream-compress src to dst in zlib format (avoids holding large compiled models in memory)."""
    comp = zlib.compressobj(level)
    with src.open("rb") as fin, dst.open("wb") as fout:
        while chunk := fin.read(chunk_size):
            data = comp.compress(chunk)
            if data:
                fout.write(data)
        tail = comp.flush()
        if tail:
            fout.write(tail)


def decompress_file(src: Path, dst: Path, chunk_size: int = CHUNK_BYTES) -> None:
    """Stream-decompress a zlib-compressed file from src to dst with bounded chunk memory."""
    decomp = zlib.decompressobj()
    try:
        with src.open("rb") as fin, dst.open("wb") as fout:
            while chunk := fin.read(chunk_size):
                data = decomp.decompress(chunk, chunk_size)
                if data:
                    fout.write(data)
                while decomp.unconsumed_tail:
                    data = decomp.decompress(decomp.unconsumed_tail, chunk_size)
                    if data:
                        fout.write(data)
                    else:
                        break
            while True:
                tail = decomp.flush(chunk_size)
                if not tail:
                    break
                fout.write(tail)
        if not decomp.eof:
            raise zlib.error(f"{src}: incomplete or truncated zlib stream")
    except zlib.error:
        dst.unlink(missing_ok=True)
        raise


def describe_arrays(arrays: dict) -> dict[str, dict]:
    """Per-array shape, dtype and units for the self-describing log metadata (.json)."""
    return {
        name: {
            "shape": [int(x) for x in arr.shape],
            "dtype": str(arr.dtype),
            "units": ARRAY_UNITS.get(name, "unknown"),
        }
        for name, arr in sorted(arrays.items())
    }


def log_paths(out_dir, seed):
    base = Path(out_dir) / "log"
    return base / f"seed_{seed:04d}.npz", base / f"seed_{seed:04d}.json", base / f"seed_{seed:04d}.mjb"


def run_and_log(case_mod, seed, out_dir, key_bodies=None, energy_flag=False, save=True, case_path=None):
    """Run one seed through case_mod.run_episode with the logger attached.  Returns (arrays, meta)."""
    npz, js, mjb = log_paths(out_dir, seed)
    lg = Logger(key_bodies=key_bodies, energy_flag=energy_flag, model_path=mjb if save else None)
    t0 = time.monotonic()
    res = case_mod.run_episode(seed, on_step=lg.on_step, model_hook=lg.model_hook)
    wall = time.monotonic() - t0
    arrays = lg.finalize()
    m = lg.m
    meta = {
        "seed": int(seed),
        "case": str(case_path or getattr(case_mod, "__file__", "?")),
        "n_rows": len(arrays["time"]),
        "timestep": float(m.opt.timestep),
        "state_hash": res.get("state_hash"),
        "segment_hash": res.get("segment_hash"),
        "log_digest": digest_arrays(arrays),
        "energy_flag": bool(energy_flag),
        "wall_seconds_run_and_log": wall,
        "mujoco": mujoco.__version__,
        "numpy": np.__version__,
        "names": lg.names(),
        "phase_names": dict(PHASE_NAMES),
        "arrays": describe_arrays(arrays),
        "geom_char_size": [None if not np.isfinite(x) else float(x) for x in geom_char_size(m)],
        "body_driven": driven_bodies(m).astype(bool).tolist(),
        "body_static": lg.static.tolist(),
        "geom_body": [int(b) for b in m.geom_bodyid],
        "warning_names": WARNING_NAMES,
        "cnstr_names": {str(k): v for k, v in CNSTR_NAMES.items()},
        "opt_iterations": int(m.opt.iterations),
        "gravity": [float(x) for x in lg.grav],
        "controller": lg.controller,
        "run_result": {k: v for k, v in res.items() if k != "_arrays" and _jsonable(v)},
    }
    if save:
        npz.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(npz, **arrays)
        js.write_text(json.dumps(meta, indent=1, sort_keys=True))
        compress_file(mjb, Path(str(mjb) + ".gz"))
        mjb.unlink()
    return arrays, meta


def _jsonable(v) -> bool | None:
    try:
        json.dumps(v)
        return True
    except TypeError:
        return False


def load_model(log):
    """MjModel of a logged run (saved as seed_XXXX.mjb.gz, or .mjb)."""
    import tempfile

    p = log.mjb_path
    if p.exists():
        return mujoco.MjModel.from_binary_path(str(p))
    gz = Path(str(p) + ".gz")
    with tempfile.TemporaryDirectory() as td:
        q = Path(td) / "m.mjb"
        decompress_file(gz, q)
        return mujoco.MjModel.from_binary_path(str(q))


class Log:
    """Loaded log of one seed: attribute access to every npz array plus `.meta`, `.model()`, helpers."""

    def __init__(self, out_dir, seed=None) -> None:
        base = Path(out_dir)
        if (base / "log").is_dir():
            base = base / "log"
        if seed is None:
            files = sorted(base.glob("seed_*.npz"))
            if not files:
                raise SystemExit(f"no seed_*.npz in {base}")
            seed = int(files[0].stem.split("_")[1])
        self.dir, self.seed = base, int(seed)
        self.npz_path = base / f"seed_{seed:04d}.npz"
        self.mjb_path = base / f"seed_{seed:04d}.mjb"
        self.meta = json.loads((base / f"seed_{seed:04d}.json").read_text())
        with np.load(self.npz_path) as z:
            self.a = {k: z[k] for k in z.files}
        self.T = len(self.a["time"])
        self._m = None
        off = self.a["contact_offset"]
        self.contact_slot = np.repeat(np.arange(self.T), np.diff(off))
        d = self.a["contact_dist"]
        pen = np.full(self.T, 0.0)
        if len(d):
            np.maximum.at(pen, self.contact_slot, -d)
        pen[~self.a["step_valid"]] = np.nan
        self.max_pen = pen  # metres, >= 0 (0 if no contact penetrates), NaN in the last row (no step data)

    def __getattr__(self, name):
        a = self.__dict__.get("a")
        if a is not None and name in a:
            return a[name]
        raise AttributeError(name)

    def model(self):
        """Cached MjModel for this log; returns one shared instance, so copy it before mutating fields."""
        if self._m is None:
            self._m = load_model(self)
        return self._m

    @property
    def names(self):
        return self.meta["names"]

    def contact_slice(self, j):
        return slice(int(self.a["contact_offset"][j]), int(self.a["contact_offset"][j + 1]))

    def contact_force_world(self):
        """(n_contacts, 3) world-frame force on geom2 from geom1 (normal + tangential parts)."""
        R = self.a["contact_frame"].reshape(-1, 3, 3)
        return np.einsum("nji,nj->ni", R, self.a["contact_force"][:, :3])

    def normal_force_stats(self):
        """per row: sum and max of the normal contact force (N)."""
        fn = self.a["contact_force"][:, 0] if len(self.a["contact_force"]) else np.zeros(0)
        tot, mx = np.zeros(self.T), np.zeros(self.T)
        if len(fn):
            np.add.at(tot, self.contact_slot, fn)
            np.maximum.at(mx, self.contact_slot, fn)
        return tot, mx

    def series(self, spec):
        """Resolve a quantity name to (label, array of length T).

        spec = <name>[idx,...][:norm]  where <name> is a derived name or an npz array with T rows;
        idx entries are ints or names (key body / geom / actuator / joint / dof names)."""
        s = spec.strip()
        norm = False
        if s.endswith(":norm"):
            norm, s = True, s[:-5]
        idx = []
        if "[" in s:
            s, rest = s.split("[", 1)
            idx = [t.strip() for t in rest.rstrip("]").split(",") if t.strip()]
        derived = {
            "energy": lambda: self.a["mech_energy"],
            "mech_energy": lambda: self.a["mech_energy"],
            "kinetic_energy": lambda: self.a["kinetic_energy"],
            "max_penetration_mm": lambda: self.max_pen * 1e3,
            "penetration": lambda: self.max_pen * 1e3,
            "normal_force_total": lambda: self.normal_force_stats()[0],
            "normal_force_max": lambda: self.normal_force_stats()[1],
            "actuator_work": lambda: self.a["actuator_work_cum"].sum(axis=1),
            "actuator_power_total": lambda: self.a["actuator_power"].sum(axis=1),
        }
        if s in derived:
            arr = np.asarray(derived[s](), float)
        elif s in self.a and self.a[s].shape[:1] == (self.T,):
            arr = np.asarray(self.a[s], float)
        else:
            raise SystemExit(
                f"unknown quantity '{spec}'; derived: {sorted(derived)}; arrays: "
                f"{sorted(k for k, v in self.a.items() if v.shape[:1] == (self.T,))}"
            )
        names = self.names
        lookup = {}
        if s.startswith("body_"):
            lookup = {n: i for i, n in enumerate(names["key_bodies"])}
        elif s.startswith(("ctrl", "actuator_")):
            lookup = {n: i for i, n in enumerate(names["actuator"])}
        elif s.startswith(("qvel", "qacc", "qfrc_")):
            lookup = {n: i for i, n in enumerate(names["dof"])}
        elif s.startswith("geom_"):
            lookup = {n: i for i, n in enumerate(names["key_geoms"])}
        for t in idx:
            i = int(t) if t.lstrip("-").isdigit() else lookup.get(t)
            if i is None:
                raise SystemExit(f"index '{t}' of '{spec}' not understood; known names: {sorted(lookup)}")
            arr = arr[:, i] if arr.ndim == 2 else arr[:, i, ...]
        if norm and arr.ndim > 1:
            arr = np.linalg.norm(arr.reshape(self.T, -1), axis=1)
        return spec, arr
