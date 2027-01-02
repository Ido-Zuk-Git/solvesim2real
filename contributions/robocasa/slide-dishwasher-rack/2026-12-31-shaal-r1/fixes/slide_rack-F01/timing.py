"""timing.py ENV ROBOT[,ROBOT] still|noise STEPS: wall time of env.step (after 5 untimed steps); one JSON line.
still: zero actions, no joint passes a limit. noise: uniform random actions (seed 1), a Panda passes one within 3 s."""
import json, logging, resource, sys, time
import numpy as np
import robosuite as suite
from robosuite.controllers import load_composite_controller_config
from robosuite.utils.log_utils import ROBOSUITE_DEFAULT_LOGGER as L

L.setLevel(logging.ERROR)
e, robots, pol, n = sys.argv[1], sys.argv[2].split(","), sys.argv[3], int(sys.argv[4])
cfg = [load_composite_controller_config(controller="BASIC" if r == "XArm7" else None, robot=r) for r in robots]
env = suite.make(e, robots=robots if len(robots) > 1 else robots[0], controller_configs=cfg if len(cfg) > 1 else cfg[0],
                 has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0)
np.random.seed(0)
env.reset()
low, high = (np.clip(x, -1, 1) for x in env.action_spec)
rng = np.random.default_rng(1)
A = [rng.uniform(low, high) if pol == "noise" else np.zeros(env.action_dim) for _ in range(n + 5)]
for a in A[:5]:
    env.step(a)
t = time.perf_counter()
for a in A[5:]:
    env.step(a)
w = time.perf_counter() - t
import hashlib
stopped = any(getattr(r.composite_controller, "stopped_qpos", {}) for r in env.robots)
print(json.dumps(dict(wall_s=w, steps=n * 25, peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, stopped=stopped,
                      state_hash=hashlib.sha256(env.sim.data.qpos.tobytes() + env.sim.data.qvel.tobytes()).hexdigest())))
