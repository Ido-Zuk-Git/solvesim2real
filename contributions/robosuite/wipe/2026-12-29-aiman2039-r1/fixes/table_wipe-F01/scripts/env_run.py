"""env_run.py --env NAME --robots A[,B] --seed N --steps N --out DIR [--mode random|press|override|lift_pad]

One seeded rollout of a robosuite environment (run with PYTHONPATH=<export> $PY). Prints and writes DIR/run.json: state hash
of every control step, wall time of the stepping loop, steps, and the friction of every pad/table contact seen.
press: Wipe only; the pad is pushed down on the table and moved sideways. override: as press, with the user's own
task_config (friction 0.1). lift_pad: the environment with the wiping pad as gripper.
"""
import argparse
import hashlib
import json
import os
import resource
import time

import numpy as np
import robosuite

p = argparse.ArgumentParser()
p.add_argument("--env", required=True)
p.add_argument("--robots", required=True)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=100)
p.add_argument("--out", required=True)
p.add_argument("--mode", default="random")
a = p.parse_args()
kw = {}
if a.env == "Wipe":
    from robosuite.environments.manipulation.wipe import DEFAULT_WIPE_CONFIG

    cfg = dict(DEFAULT_WIPE_CONFIG, early_terminations=False)
    if a.mode == "override":
        cfg["table_friction"] = [0.1, 0.005, 0.0001]
    kw["task_config"] = cfg
if a.mode == "lift_pad":
    kw["gripper_types"] = "WipingGripper"
r = a.robots.split(",")
env = robosuite.make(a.env, robots=r if len(r) > 1 else r[0], has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, horizon=a.steps + 1, ignore_done=True, seed=a.seed, control_freq=20, **kw)
np.random.seed(a.seed)
env.reset()
rng = np.random.default_rng(a.seed)
lo, hi = env.action_spec
m, d = env.sim.model._model, env.sim.data._data
name = lambda g: m.geom(g).name or ""
h, mus = hashlib.sha256(), set()
wall = 0.0
for i in range(a.steps):
    act = rng.uniform(lo, hi)
    if a.mode in ("press", "override", "lift_pad"):
        act = np.zeros_like(lo)
        act[2] = -0.2
        act[:2] = 0.2 * np.array([np.sin(i / 15), np.cos(i / 15)])
    t = time.perf_counter()
    env.step(act)
    wall += time.perf_counter() - t
    h.update(d.qpos.tobytes() + d.qvel.tobytes())
    for c in d.contact[: d.ncon]:
        n = {name(c.geom1), name(c.geom2)}
        if "table_collision" in n and any("wiping" in x for x in n):
            mus.add(round(float(c.friction[0]), 6))
table = [round(float(m.geom_friction[g][0]), 6) for g in range(m.ngeom) if name(g) == "table_collision"]
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
out = dict(env=a.env, robots=a.robots, mode=a.mode, seed=a.seed, steps=a.steps, state_hash=h.hexdigest(), wall_s=wall,
           peak_rss_mb=rss / (1 << 20 if os.uname().sysname == "Darwin" else 1 << 10),
           pad_table_contact_mu=sorted(mus), table_mu=table, sim_file=robosuite.__file__)
os.makedirs(a.out, exist_ok=True)
json.dump(out, open(os.path.join(a.out, "run.json"), "w"), indent=1)
print(json.dumps(out))
