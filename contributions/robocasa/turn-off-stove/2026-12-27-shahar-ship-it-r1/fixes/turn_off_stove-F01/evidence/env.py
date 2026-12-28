"""env.py --export DIR --env NAME --seed S --out DIR [--steps N] [--model]: one other environment with seeded random actions (PandaOmron, or Panda for robosuite's own).
Writes DIR/run.json (wall_s, peak_rss_mb, state_hash, energy, warnings, how far knobs moved untouched) and state.npz; the last line on stdout is run.json."""
import argparse, hashlib, json, pathlib, resource, sys, time
a = argparse.ArgumentParser(); a.add_argument("--export"); a.add_argument("--env"); a.add_argument("--seed", type=int); a.add_argument("--out"); a.add_argument("--steps", type=int, default=100)
a = a.parse_args(); ex = str(pathlib.Path(a.export).resolve()); sys.path.insert(0, ex)
import numpy as np, mujoco, robosuite, robocasa
import robocasa.models.fixtures.counter as counter
from robosuite.controllers import load_composite_controller_config
assert robocasa.__file__.startswith(ex) and robosuite.__file__.startswith(ex)
counter.set = lambda x=(): dict.fromkeys(x)          # the order of this set follows memory addresses (SCENE.md (not included), notes)
kitchen = a.env in robocasa.ALL_KITCHEN_ENVIRONMENTS; robot = "PandaOmron" if kitchen else "Panda"
kw = dict(layout_ids=a.seed % 10 + 1, style_ids=a.seed % 10 + 1, obj_instance_split="target", translucent_robot=False) if kitchen else {}
t0 = time.perf_counter()
np.random.seed(a.seed); import random; random.seed(a.seed)
env = robosuite.make(a.env, robots=robot, controller_configs=load_composite_controller_config(controller=None, robot=robot), has_renderer=False,
                     has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, control_freq=20, seed=a.seed, **kw)
env.reset(); m, d = env.sim.model._model, env.sim.data._data
rng = np.random.default_rng(a.seed); h = hashlib.sha256(); lo, hi = env.action_spec; Q = []
kn = [j for j in range(m.njnt) if "knob" in (mujoco.mj_id2name(m, 3, j) or "").lower()]; q0 = d.qpos[[m.jnt_qposadr[j] for j in kn]].copy() if kn else np.zeros(0)
for i in range(a.steps):
    act = rng.uniform(lo, hi) * .5
    if kitchen: act[-5:] = [0, 0, 0, 0, -1]
    env.step(act); h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes()); Q.append(d.qpos.copy())
wall = time.perf_counter() - t0
isk = np.array([j in kn for j in range(m.njnt)]); nk = np.ones(m.nq, bool); nk[[m.jnt_qposadr[j] for j in kn]] = False
r = {"env": a.env, "seed": a.seed, "wall_s": wall, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == "darwin" else 1 << 10),
     "state_hash": h.hexdigest(), "knobs": len(kn), "knob_moved_max_deg": float(np.degrees(np.abs(d.qpos[[m.jnt_qposadr[j] for j in kn]] - q0).max())) if kn else 0.0,
     "warnings": {str(mujoco.mjtWarning(i)).split("_")[-1]: int(d.warning[i].number) for i in range(len(d.warning)) if d.warning[i].number}, "qvel_max": float(np.abs(d.qvel).max())}
o = pathlib.Path(a.out); o.mkdir(parents=True, exist_ok=True); (o / "run.json").write_text(json.dumps(r))
f = {k: np.array(getattr(m, k)) for k in ("geom_friction", "geom_priority", "geom_solref", "geom_condim", "dof_armature", "dof_frictionloss", "dof_damping", "dof_solimp", "dof_solref", "body_mass", "geom_pos", "geom_size", "body_pos")}
np.savez(o / "state.npz", Q=np.array(Q), nk=nk, kdof=np.array([m.jnt_dofadr[j] for j in kn], int), kbody=np.array([m.jnt_bodyid[j] for j in kn], int), geom_bodyid=m.geom_bodyid,
         names=np.array([mujoco.mj_id2name(m, 3, j) for j in kn]), geom_contype=m.geom_contype, **f)
print(json.dumps(r))
