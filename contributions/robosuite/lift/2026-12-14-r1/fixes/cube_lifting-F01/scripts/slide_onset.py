"""Contact-level trace of a scripted Lift grasp's hold, at every env.step (return point 2: what starts a slide).

Same policy and arguments as hold_trace.py (spread.py policy). For every env.step of the hold it logs:
- the object's rotation relative to the grip site since the start of the hold;
- every contact of the object: the two geoms, the contact point in the grip-site frame (mm), the normal force f_n (N),
  the tangential force |f_t| (N), the friction use |f_t| / (mu f_n), the tangential slip speed at the contact (mm/s,
  from efc_vel of its friction rows), the penetration (mm, -dist);
- the gripper's joint positions, the grip site's speed, and whether ManipulationEnv._object_held() is true (if present);
- the Newton iterations of the last substep.
Run on an export (as is or fixed), under pjl/capped.sh.
usage: slide_onset.py --gripper Robotiq85Gripper --seed 5 --offset 0.0 --depth -0.01 [--hold 5] --out X.json
"""
import argparse
import json

import mujoco
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("--robots", default="Panda")
p.add_argument("--gripper", default="default")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--offset", type=float, default=0.01)
p.add_argument("--depth", type=float, default=0.0)
p.add_argument("--hold", type=float, default=5.0)
p.add_argument("--set", action="append", default=[])
p.add_argument("--sub", nargs=2, type=float, default=None, help="also log every physics substep between these times (s)")
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite  # noqa: E402
import robosuite.environments.manipulation.manipulation_env as me  # noqa: E402

for kv in a.set:
    k, v = kv.split("=")
    setattr(me, k, type(getattr(me, k))(float(v)))

kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True)
kw["seed"] = a.seed
if a.gripper != "default":
    kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make("Lift", **kw)
env.reset()
sim, m, d = env.sim, env.sim.model._model, env.sim.data._data
robot = env.robots[0]
arm = robot.arms[0]
gripper = robot.gripper[arm]
site = robot.eef_site_id[arm]
adim, gdof = env.action_dim, gripper.dof
ob = sim.model.body_name2id(env.cube.root_body)
try:
    gl = sim.model.geom_name2id(gripper.important_geoms["left_fingerpad"][0])
    gr = sim.model.geom_name2id(gripper.important_geoms["right_fingerpad"][0])
    cd = d.geom_xpos[gr] - d.geom_xpos[gl]
except (ValueError, IndexError, KeyError):
    cd = d.site_xmat[site].reshape(3, 3)[:, 1].copy()
cd[2] = 0
cd /= np.linalg.norm(cd)
perp = np.array([-cd[1], cd[0], 0.0])
obj0 = d.xpos[ob].copy()
txy = obj0[:2] + a.offset * perp[:2]


def act(t, g):
    u = np.zeros(adim)
    u[:3] = np.clip((t - d.site_xpos[site]) * 20.0, -1, 1)
    u[adim - gdof:] = g
    return u


hz = int(env.control_freq)
up = np.r_[txy, obj0[2] + a.depth + 0.15]
for T, g, s in ((np.r_[txy, obj0[2] + 0.1], -1, 2.0), (np.r_[txy, obj0[2] + a.depth], -1, 2.0),
                (np.r_[txy, obj0[2] + a.depth], 1, 1.5), (up, 1, 2.5)):
    for _ in range(int(s * hz)):
        env.step(act(T, g))

gjoints = [sim.model.joint_name2id(j) for j in gripper.joints]
name = {i: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, i) for i in range(m.ngeom)}


def rel():
    Rs = d.site_xmat[site].reshape(3, 3)
    return Rs.T @ d.xmat[ob].reshape(3, 3)


def contacts():
    f6 = np.zeros(6)
    Rs = d.site_xmat[site].reshape(3, 3)
    out = []
    for i in range(d.ncon):
        c = d.contact[i]
        b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
        if ob not in (b1, b2):
            continue
        mujoco.mj_contactForce(m, d, i, f6)
        other = c.geom2 if b1 == ob else c.geom1
        ft = float(np.hypot(f6[1], f6[2]))
        adr = c.efc_address
        slip = float(np.linalg.norm(d.efc_vel[adr + 1: adr + 3])) * 1e3 if adr >= 0 and c.dim >= 3 else None
        out.append(dict(
            geom=name[other], pos_mm=[round(float(x) * 1e3, 2) for x in Rs.T @ (c.pos - d.site_xpos[site])],
            fn=round(float(f6[0]), 3), ft=round(ft, 3), use=round(ft / (c.friction[0] * f6[0]), 3) if f6[0] > 1e-9 else None,
            slip_mm_s=None if slip is None else round(slip, 3), pen_mm=round(-float(c.dist) * 1e3, 3)))
    return out


def site_speed():
    v6 = np.zeros(6)
    mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_SITE, site, v6, 0)
    return float(np.linalg.norm(v6[3:]))


R0 = rel()
rows = []
subrows = []
if a.sub:
    f2 = env.sim.step2
    ten = [sim.model.tendon_name2id(n) for n in ("gripper0_right_finger2_12_cpl", "gripper0_right_finger1_12_cpl")] \
        if "Robotiq85" in a.gripper else []

    def step2_log():
        f2()
        if a.sub[0] <= d.time <= a.sub[1]:
            subrows.append(dict(
                t=round(float(d.time), 4), rot_deg=round(float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ rel()) - 1) / 2, -1, 1)))), 4),
                gripper_qpos=[round(float(d.qpos[m.jnt_qposadr[j]]), 5) for j in gjoints],
                gripper_qvel=[round(float(d.qvel[m.jnt_dofadr[j]]), 4) for j in gjoints],
                tendon_length=[round(float(d.ten_length[k]), 4) for k in ten], niter=int(d.solver_niter[0]),
                contacts=[(c["geom"], c["fn"], c["use"], c["slip_mm_s"]) for c in contacts() if c["fn"] > 0.5],
                all_contacts=contacts()))

    env.sim.step2 = step2_log
for i in range(int(a.hold * hz)):
    held = bool(env._object_held()) if hasattr(env, "_object_held") else None
    env.step(act(up, 1))
    R = rel()
    rows.append(dict(
        t=round(float(d.time), 3), rot_deg=round(float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ R) - 1) / 2, -1, 1)))), 4),
        held=held, impratio=float(m.opt.impratio), niter=int(d.solver_niter[0]),
        site_speed_mm_s=round(site_speed() * 1e3, 3),
        gripper_qpos=[round(float(d.qpos[m.jnt_qposadr[j]]), 5) for j in gjoints],
        cube_z_mm=round(float(d.xpos[ob][2] - obj0[2]) * 1e3, 2), contacts=contacts()))
json.dump(dict(args=vars(a), rows=rows, substeps=subrows), open(a.out, "w"))
for r in rows:
    loaded = [c for c in r["contacts"] if c["fn"] > 0.5]
    print(r["t"], r["rot_deg"], r["held"], len(r["contacts"]), len(loaded),
          [(c["geom"], c["fn"], c["use"]) for c in loaded])
