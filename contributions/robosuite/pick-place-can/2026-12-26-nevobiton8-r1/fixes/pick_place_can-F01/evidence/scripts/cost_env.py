"""cost_env.py EXPORT_WITHOUT EXPORT_WITH SIDE ENV:ROBOTS SEED: times 200 control steps (10 s) of an environment; the last line is JSON for pjl/cost.py."""
import json, os, resource, sys, time
exp = os.path.realpath(sys.argv[1] if sys.argv[3] == "without" else sys.argv[2])
sys.path.insert(0, exp)
import numpy as np
import robosuite
assert robosuite.__file__.startswith(exp)
name, robots = sys.argv[4].split(":"); robots = robots.split("+")
env = robosuite.make(name, robots=robots if len(robots) > 1 else robots[0], has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, ignore_done=True, control_freq=20, seed=int(sys.argv[5]))
env.reset()
rng = np.random.default_rng(int(sys.argv[5])); acts = 0.1 * rng.uniform(-1, 1, (220, env.action_dim))
for r0 in range(0, 220, 40): acts[r0:r0 + 20, -1] = 1
for a in acts[:20]: env.step(a)                      # compiled functions are ready
t = time.perf_counter()
for a in acts[20:]: env.step(a)
print(json.dumps(dict(wall_s=time.perf_counter() - t, peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)))
