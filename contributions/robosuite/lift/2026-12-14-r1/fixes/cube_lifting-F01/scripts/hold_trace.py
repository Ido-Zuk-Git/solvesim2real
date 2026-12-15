"""Time series of a scripted grasp's hold (spread.py policy, Lift): rotation of the object relative to the grip site
since the start of the hold, the same relative to the left finger pad's body, and the friction use |f_t| / (mu f_n) of the object's loaded contacts (f_n > 0.5 N),
every 0.25 s. Run on an export (as is or fixed).
usage: hold_trace.py --gripper G --robots R --seed S --offset O --depth D --out X.json"""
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
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite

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


def rel():
    Rs = d.site_xmat[site].reshape(3, 3)
    return Rs.T @ d.xmat[ob].reshape(3, 3)


def friction_use():
    f6 = np.zeros(6)
    out = []
    for i in range(d.ncon):
        c = d.contact[i]
        if ob not in (m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]):
            continue
        mujoco.mj_contactForce(m, d, i, f6)
        if f6[0] > 0.5:
            out.append(round(float(np.hypot(f6[1], f6[2]) / (c.friction[0] * f6[0])), 3))
    return out


pad_body = m.geom_bodyid[gl] if "gl" in globals() else None


def rel_pad():
    Rp = d.xmat[pad_body].reshape(3, 3)
    return Rp.T @ d.xmat[ob].reshape(3, 3)


R0 = rel()
P0 = rel_pad() if pad_body is not None else None
rows = []
for i in range(int(a.hold * hz)):
    env.step(act(up, 1))
    if (i + 1) % int(hz / 4) == 0:
        R = rel()
        ang = float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ R) - 1) / 2, -1, 1))))
        row = dict(t=round(float(d.time), 2), rot_deg=round(ang, 3), friction_use=friction_use())
        if P0 is not None:
            P = rel_pad()
            row["rot_rel_left_pad_deg"] = round(float(np.degrees(np.arccos(np.clip((np.trace(P0.T @ P) - 1) / 2, -1, 1)))), 3)
        rows.append(row)
json.dump(dict(args=vars(a), rows=rows), open(a.out, "w"))
for r in rows:
    print(r["t"], r["rot_deg"], r.get("rot_rel_left_pad_deg"), r["friction_use"])
