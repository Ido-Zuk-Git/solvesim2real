"""Copy of the Reviewer's runs/review/grasp_run.py (same policy and timing), plus --set NAME=VALUE, which sets a module
constant of manipulation_env before the environment is made (only on an export that has the fix). One process = one run.

Run with an export first on the path (README "Your own scripts"):
  PYTHONPATH=<export> SIM_ROOT_ROBOSUITE=<export> MUJOCO_GL=disabled pjl/capped.sh $PY grasp_run.py --env PickPlaceMilk --out x.json

Policy: move the grip site above the object, descend to its centre, close, lift 0.15 m, then keep the arm still with
the gripper closed until --steps env.steps have been taken (a full-length episode: the hold is most of the run).
Reports: object rotation and displacement relative to the grip site over the hold, whether it was lifted, the number
of env.steps in which ManipulationEnv._object_held() is true (--diag only; costs time, not used for timing), a sha256
of (qpos, qvel) after every env.step, the wall time of each phase, of the stepping loop and of the whole process
(from interpreter start), and the peak RSS.
"""
import argparse
import hashlib
import json
import resource
import time

T0 = time.time()
import numpy as np  # noqa: E402


def ang(A, B):
    return float(np.degrees(np.arccos(np.clip((np.trace(A.T @ B) - 1) / 2, -1, 1))))


p = argparse.ArgumentParser()
p.add_argument("--env", default="Lift")
p.add_argument("--robots", default="Panda")
p.add_argument("--gripper", default=None)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=500)
p.add_argument("--offset", type=float, default=0.0)
p.add_argument("--random", action="store_true", help="small random actions instead of the grasp")
p.add_argument("--diag", action="store_true")
p.add_argument("--set", action="append", default=[])
p.add_argument("--out", required=True)
a = p.parse_args()

import robosuite as suite  # noqa: E402
import robosuite.environments.manipulation.manipulation_env as me  # noqa: E402

for kv in a.set:
    k, v = kv.split("=")
    setattr(me, k, type(getattr(me, k))(float(v)))

kw = dict(robots=a.robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True,
          seed=a.seed)
if a.gripper:
    kw["gripper_types"] = a.gripper
np.random.seed(a.seed)
env = suite.make(a.env, **kw)
env.reset()
d = env.sim.data
h = hashlib.sha256()
n = {"held": 0, "steps": 0}


def step(u):
    if a.diag and getattr(env, "_object_held", None) and env._object_held():
        n["held"] += 1
    env.step(u)
    n["steps"] += 1
    h.update(d.qpos.tobytes())
    h.update(d.qvel.tobytes())


out = {}
t_loop = time.time()
if a.random:
    rng = np.random.default_rng(a.seed)
    lo, hi = env.action_spec
    while n["steps"] < a.steps:
        step(0.3 * rng.uniform(lo, hi))
else:
    robot = env.robots[0]
    arm = robot.arms[0]
    gdof = robot.gripper[arm].dof
    site = robot.eef_site_id[arm]
    if a.env.startswith("PickPlace"):
        body = env.objects[env.object_id].root_body
    elif a.env == "Lift":
        body = env.cube.root_body
    elif a.env == "Stack":
        body = env.cubeA.root_body
    elif a.env.startswith("NutAssembly"):
        body = env.nuts[env.nut_id].root_body
    else:
        raise SystemExit("no object for " + a.env)
    ob = env.sim.model.body_name2id(body)
    o0 = d.xpos[ob].copy()
    xy = o0[:2] + [0.0, a.offset]
    if a.env.startswith("NutAssembly"):  # grasp the nut's handle site
        xy = d.site_xpos[env.sim.model.site_name2id(env.nuts[env.nut_id].important_sites["handle"])][:2].copy()

    def act(tgt, g):
        u = np.zeros(env.action_dim)
        u[:3] = np.clip((tgt - d.site_xpos[site]) * 20.0, -1, 1)
        u[env.action_dim - gdof:] = g
        return u

    hz = int(env.control_freq)
    phases = [(np.r_[xy, o0[2] + 0.10], -1, 2.0), (np.r_[xy, o0[2]], -1, 2.0), (np.r_[xy, o0[2]], 1, 1.5),
              (np.r_[xy, o0[2] + 0.15], 1, 2.5)]
    t_ph = time.time()
    for tgt, g, s in phases:
        for _ in range(int(s * hz)):
            step(act(tgt, g))
    out["approach_lift_s"] = time.time() - t_ph
    up = phases[-1][0]
    Rs = d.site_xmat[site].reshape(3, 3)
    R0, p0 = Rs.T @ d.xmat[ob].reshape(3, 3), Rs.T @ (d.xpos[ob] - d.site_xpos[site])
    t_hold = time.time()
    n_hold0 = n["steps"]
    while n["steps"] < a.steps:
        step(act(up, 1))
    out["hold_s"] = time.time() - t_hold
    Rs = d.site_xmat[site].reshape(3, 3)
    R1, p1 = Rs.T @ d.xmat[ob].reshape(3, 3), Rs.T @ (d.xpos[ob] - d.site_xpos[site])
    out.update(object=body, hold_steps=n["steps"] - n_hold0, hold_rot_deg=ang(R0, R1),
               hold_disp_mm=float(np.linalg.norm(p1 - p0) * 1000), lift_mm=float((d.xpos[ob][2] - o0[2]) * 1000),
               lifted=bool(d.xpos[ob][2] - o0[2] > 0.05))
out.update(env=a.env, robots=a.robots, gripper=a.gripper, seed=a.seed, random=a.random, steps=n["steps"],
           held_steps=n["held"] if a.diag else None, impratio_after=float(env.sim.model.opt.impratio),
           state_hash=h.hexdigest(), set=a.set, loop_s=time.time() - t_loop, process_s=time.time() - T0,
           peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, robosuite=suite.__file__)
json.dump(out, open(a.out, "w"))
print(json.dumps(out))
