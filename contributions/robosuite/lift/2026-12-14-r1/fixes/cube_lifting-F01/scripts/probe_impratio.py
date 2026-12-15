"""Design alternative (level/balance): instead of NoSlip, raise opt.impratio only while an object is held.
Runs on the export of the fixed version: its NoSlip is switched off (GRASP_NOSLIP_ITERATIONS = 0) and env.step is
wrapped to set impratio = --impratio for the steps in which ManipulationEnv._object_held() is true (the same
condition as the fix), restoring the model value afterwards. --impratio 0 leaves impratio alone; --noslip N keeps
the fix's NoSlip with N iterations instead. Scripted grasp of spread.py, reports hold rotation/displacement relative
to the grip site, hold loop time and mean solver iterations in the hold.
usage: probe_impratio.py --env Lift --robots Panda --gripper default --seed 0 --impratio 1000 --out X.json"""
import argparse
import json
import time

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("--env", default="Lift")
p.add_argument("--robots", default="Panda")
p.add_argument("--gripper", default="default")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--offset", type=float, default=0.01)
p.add_argument("--depth", type=float, default=0.0)
p.add_argument("--hold", type=float, default=5.0)
p.add_argument("--impratio", type=float, default=0)
p.add_argument("--noslip", type=int, default=0)
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite
import robosuite.environments.manipulation.manipulation_env as me

me.GRASP_NOSLIP_ITERATIONS = a.noslip
kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True)
kw["seed"] = a.seed
if a.gripper != "default":
    kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make(a.env, **kw)
env.reset()
sim, m, d = env.sim, env.sim.model._model, env.sim.data._data
base_step = env.step
n_held = 0


def step(action):
    global n_held
    held = env._object_held()
    n_held += held
    imp = m.opt.impratio
    if held and a.impratio > 0:
        m.opt.impratio = max(imp, a.impratio)
    try:
        return base_step(action)
    finally:
        m.opt.impratio = imp


robot = env.robots[0]
arm = robot.arms[0]
gripper = robot.gripper[arm]
site = robot.eef_site_id[arm]
adim, gdof = env.action_dim, gripper.dof
obj = {"Lift": lambda: env.cube.root_body, "Stack": lambda: env.cubeA.root_body,
       "PickPlaceCan": lambda: env.objects[3].root_body}[a.env]()
ob = sim.model.body_name2id(obj)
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
        step(act(T, g))


def rel():
    Rs = d.site_xmat[site].reshape(3, 3)
    return Rs.T @ d.xmat[ob].reshape(3, 3), Rs.T @ (d.xpos[ob] - d.site_xpos[site])


R0, p0 = rel()
niter, ncon, nefc = [], [], []
t0 = time.perf_counter()
for _ in range(int(a.hold * hz)):
    step(act(up, 1))
    niter.append(int(d.solver_niter[0]))
    ncon.append(int(d.ncon))
    nefc.append(int(d.nefc))
hold_s = time.perf_counter() - t0
R1, p1 = rel()
rot = float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1))))
out = dict(env=a.env, robots=a.robots, gripper=a.gripper, seed=a.seed, impratio=a.impratio, noslip=a.noslip,
           hold_rot_rel_grip_deg=rot, hold_disp_rel_grip_mm=float(np.linalg.norm(p1 - p0) * 1000),
           lifted=bool(d.xpos[ob][2] - obj0[2] > 0.05), hold_loop_s=hold_s, n_held=int(n_held),
           solver_niter_hold_mean=float(np.mean(niter)),
           ncon_hold_mean=float(np.mean(ncon)), nefc_hold_mean=float(np.mean(nefc)), warnings=[int(w.number) for w in d.warning])
json.dump(out, open(a.out, "w"))
print(json.dumps(out))
