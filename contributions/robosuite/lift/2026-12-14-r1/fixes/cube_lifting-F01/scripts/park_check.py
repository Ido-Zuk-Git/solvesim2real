"""Checks of the clear_objects change (return point 1): what it changes in single-object PickPlace / NutAssembly.

1. --env E (a single-object env): runs the grasp policy of grasp_run.py for --steps env.steps and hashes, after every
   env.step, qpos/qvel of every dof except the free joints of the cleared objects, plus the reward. Compare the hash
   between exports: equal hashes = robot and task object bit-identical.
2. --soft: PickPlace with single_object_mode=1 and hard_reset=False, --resets resets: after each reset and 2 s of zero
   actions, reports the active object, its height above the bin floor, its contact count, and the contype/conaffinity
   of all object geoms (cleared: 0, active: as in the model).
usage: park_check.py --env PickPlaceCan --steps 1000 --out X.json | park_check.py --soft --resets 6 --out X.json
"""
import argparse
import hashlib
import json

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("--env", default="PickPlaceCan")
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=1000)
p.add_argument("--soft", action="store_true")
p.add_argument("--resets", type=int, default=6)
p.add_argument("--out", required=True)
a = p.parse_args()
import robosuite as suite  # noqa: E402

kw = dict(robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True,
          seed=a.seed)
out = dict(args=vars(a), robosuite=suite.__file__)
if a.soft:
    env = suite.make("PickPlace", single_object_mode=1, hard_reset=False, **kw)
    m = env.sim.model
    rows = []
    for r in range(a.resets):
        env.reset()
        for _ in range(40):
            env.step(np.zeros(env.action_dim))
        d = env.sim.data
        obj = env.objects[env.object_id]
        b = m.body_name2id(obj.root_body)
        ncon = sum(1 for i in range(d.ncon) if b in (m.geom_bodyid[d.contact[i].geom1], m.geom_bodyid[d.contact[i].geom2]))
        props = {}
        for o in env.objects:
            ob = m.body_name2id(o.root_body)
            g = np.flatnonzero(m.body_rootid[m.geom_bodyid] == ob)
            props[o.name] = dict(contype=sorted(set(m.geom_contype[g].tolist())),
                                 conaffinity=sorted(set(m.geom_conaffinity[g].tolist())),
                                 z=round(float(d.xpos[ob][2]), 3))
        rows.append(dict(reset=r, active=obj.name, active_z=round(float(d.xpos[b][2]), 4), active_contacts=ncon,
                         objects=props))
        print(rows[-1])
    out["rows"] = rows
else:
    np.random.seed(a.seed)
    env = suite.make(a.env, **kw)
    env.reset()
    m, d = env.sim.model, env.sim.data
    if a.env.startswith("PickPlace"):
        active, objs = env.objects[env.object_id], env.objects
    else:
        active, objs = env.nuts[env.nut_id], env.nuts
    skip = set()
    for o in objs:
        if o is not active:
            j = m.joint_name2id(o.joints[0])
            skip |= set(range(m.jnt_qposadr[j], m.jnt_qposadr[j] + 7)) | {1000 + k for k in range(m.jnt_dofadr[j], m.jnt_dofadr[j] + 6)}
    qi = np.array([i for i in range(m.nq) if i not in skip])
    vi = np.array([i for i in range(m.nv) if 1000 + i not in skip])
    robot = env.robots[0]
    arm = robot.arms[0]
    gdof = robot.gripper[arm].dof
    site = robot.eef_site_id[arm]
    ob = m.body_name2id(active.root_body)
    o0 = d.xpos[ob].copy()
    xy = o0[:2].copy()
    if a.env.startswith("NutAssembly"):
        xy = d.site_xpos[m.site_name2id(active.important_sites["handle"])][:2].copy()

    def act(tgt, g):
        u = np.zeros(env.action_dim)
        u[:3] = np.clip((tgt - d.site_xpos[site]) * 20.0, -1, 1)
        u[env.action_dim - gdof:] = g
        return u

    h = hashlib.sha256()
    hz = int(env.control_freq)
    n, rewards = 0, []
    plan = [(np.r_[xy, o0[2] + 0.10], -1, 2.0), (np.r_[xy, o0[2]], -1, 2.0), (np.r_[xy, o0[2]], 1, 1.5),
            (np.r_[xy, o0[2] + 0.15], 1, 2.5)]
    while n < a.steps:
        tgt, g = (plan[0][0], plan[0][1])
        t = n / hz
        for tg, gg, s in plan:
            tgt, g = tg, gg
            if t < s:
                break
            t -= s
        _, rew, _, _ = env.step(act(tgt, g))
        rewards.append(float(rew))
        h.update(d.qpos[qi].tobytes())
        h.update(d.qvel[vi].tobytes())
        h.update(np.float64(rew).tobytes())
        n += 1
    out.update(env=a.env, steps=n, task_hash=h.hexdigest(), reward_sum=float(np.sum(rewards)),
               active_lift_mm=float((d.xpos[ob][2] - o0[2]) * 1e3), ncon_end=int(d.ncon), nefc_end=int(d.nefc))
    print(json.dumps({k: v for k, v in out.items() if k != "args"}))
json.dump(out, open(a.out, "w"), indent=1)
