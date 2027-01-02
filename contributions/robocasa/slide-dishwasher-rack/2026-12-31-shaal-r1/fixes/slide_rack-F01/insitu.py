"""insitu.py ENV ROBOTS: the cost of the limit check inside env.step: blocks of 20 control steps with and without it, alternating,
in one process (the same machine state and memory layout for both)."""
import logging, statistics as st, sys, time
import numpy as np, robosuite as suite
from robosuite.utils.log_utils import ROBOSUITE_DEFAULT_LOGGER as L
L.setLevel(logging.ERROR)
r = sys.argv[2].split(",")
env = suite.make(sys.argv[1], robots=r if len(r) > 1 else r[0], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0)
env.reset()
ccs = [x.composite_controller for x in env.robots]
lim = [dict(c._joint_limits) for c in ccs]
a = np.zeros(env.action_dim)
for _ in range(20): env.step(a)
on, off = [], []
t_end = time.time() + 40
while time.time() < t_end:
    for side in (0, 1, 1, 0):
        for c, l in zip(ccs, lim): c._joint_limits = dict(l) if side else {}
        t = time.perf_counter()
        for _ in range(20): env.step(a)
        (on if side else off).append((time.perf_counter() - t) / 500 * 1e6)
d = [x - y for x, y in zip(on, off)]
print(sys.argv[1], r, f"step without {st.median(off):.1f} us; check adds median {st.median(d):.2f} us = {100*st.median(d)/st.median(off):.2f} % ({len(d)} pairs, stopped={any(c.stopped_qpos for c in ccs)})")
