"""reset_open.py EXPORT: Lift with a Panda; finger opening right after a reset and after 0.2 s of open commands."""
import os, sys
exp = os.path.realpath(sys.argv[1]); sys.path.insert(0, exp)
import numpy as np, robosuite
assert os.path.realpath(robosuite.__file__).startswith(exp)
env = robosuite.make("Lift", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0); env.reset()
w = lambda: 1e3 * float(np.ptp(env.sim.data.qpos[env.robots[0]._ref_gripper_joint_pos_indexes["right"]]))
a = np.zeros(env.action_dim); a[-1] = -1; w0 = w()
for _ in range(4): env.step(a)
print(f"after the reset {w0:.1f} mm, after 0.2 s of open commands {w():.1f} mm")
