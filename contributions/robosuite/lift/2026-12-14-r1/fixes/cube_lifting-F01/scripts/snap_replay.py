"""Replays one physics substep of a scripted Lift grasp's hold from a saved state, with different solver settings
(return point 2: is the force collapse at the slide onset real dynamics or a solver artefact?).

Runs the policy of slide_onset.py up to the first substep whose time is >= --t (inside env.step, after mj_step2 of the
previous substep), saves the full integration state (qpos, qvel, act, ctrl, applied forces, warmstart), and replays
mj_step1 + mj_step2 from it for every setting. Per setting: Newton iterations, the object's contacts (other geom,
normal force, friction use) and the gripper joint velocities after the substep.
Settings: NAME=VALUE pairs of model options separated by ',', e.g. "impratio=3000" "impratio=3000,tolerance=1e-12";
"nowarm" disables warmstart.
usage: snap_replay.py --gripper Robotiq85Gripper --seed 5 --offset 0 --depth -0.01 --t 11.670 --settings S1 S2 ... --out X.json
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
p.add_argument("--t", type=float, required=True)
p.add_argument("--settings", nargs="+", required=True)
p.add_argument("--out", required=True)
a = p.parse_args()
import robosuite as suite  # noqa: E402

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
gjoints = [sim.model.joint_name2id(j) for j in gripper.joints]
spec = mujoco.mjtState.mjSTATE_INTEGRATION
saved = {}
f2 = env.sim.step2


def step2_save():
    f2()
    if "state" not in saved and d.time >= a.t - 1e-9:
        st = np.empty(mujoco.mj_stateSize(m, spec))
        mujoco.mj_getState(m, d, st, spec)
        saved["state"], saved["time"] = st, float(d.time)
        saved["impratio"] = float(m.opt.impratio)  # the value in force inside this env.step


env.sim.step2 = step2_save
for T, g, s in ((np.r_[txy, obj0[2] + 0.1], -1, 2.0), (np.r_[txy, obj0[2] + a.depth], -1, 2.0),
                (np.r_[txy, obj0[2] + a.depth], 1, 1.5), (up, 1, 2.5)):
    for _ in range(int(s * hz)):
        env.step(act(T, g))
while "state" not in saved:
    env.step(act(up, 1))

name = {i: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, i) for i in range(m.ngeom)}
d2 = mujoco.MjData(m)
opt0 = {k: getattr(m.opt, k) for k in ("impratio", "tolerance", "iterations", "ls_tolerance", "ls_iterations")}
flags0 = m.opt.disableflags
rows = []
for s in a.settings:
    for k, v in opt0.items():
        setattr(m.opt, k, v)
    m.opt.disableflags = flags0
    m.opt.impratio = saved["impratio"]
    for kv in s.split(","):
        if kv == "nowarm":
            m.opt.disableflags = flags0 | mujoco.mjtDisableBit.mjDSBL_WARMSTART
        else:
            k, v = kv.split("=")
            setattr(m.opt, k, type(getattr(m.opt, k))(float(v)))
    mujoco.mj_setState(m, d2, saved["state"], spec)
    d2.time = saved["time"]
    mujoco.mj_step1(m, d2)
    mujoco.mj_step2(m, d2)
    f6 = np.zeros(6)
    cons = []
    for i in range(d2.ncon):
        c = d2.contact[i]
        if ob in (m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]):
            mujoco.mj_contactForce(m, d2, i, f6)
            other = c.geom2 if m.geom_bodyid[c.geom1] == ob else c.geom1
            ft = float(np.hypot(f6[1], f6[2]))
            cons.append((name[other], round(float(f6[0]), 3), round(ft / (c.friction[0] * f6[0]), 3) if f6[0] > 1e-9 else None))
    stats = [dict(improvement=float(d2.solver[j].improvement), gradient=float(d2.solver[j].gradient))
             for j in range(min(int(d2.solver_niter[0]), 200))]
    allc = []
    for i in range(d2.ncon):
        c = d2.contact[i]
        mujoco.mj_contactForce(m, d2, i, f6)
        allc.append((name[c.geom1], name[c.geom2], round(float(c.dist) * 1e3, 3), round(float(f6[0]), 3)))
    efc = {}
    for i in range(d2.nefc):
        key = "%s:%d" % (mujoco.mjtConstraint(d2.efc_type[i]).name, d2.efc_id[i])
        efc[key] = round(efc.get(key, 0.0) + float(d2.efc_force[i]), 4)
    rows.append(dict(setting=s, all_contacts=allc, efc_force_by_constraint=efc, impratio=float(m.opt.impratio), niter=int(d2.solver_niter[0]), contacts=cons,
                     gripper_qvel=[round(float(d2.qvel[m.jnt_dofadr[j]]), 4) for j in gjoints], last_stats=stats[-2:]))
    print(s, "niter", rows[-1]["niter"], "qvel", rows[-1]["gripper_qvel"], cons)
for k, v in opt0.items():
    setattr(m.opt, k, v)
m.opt.disableflags = flags0
json.dump(dict(args=vars(a), saved_time=saved["time"], impratio_in_step=saved["impratio"], rows=rows), open(a.out, "w"),
          indent=1)
