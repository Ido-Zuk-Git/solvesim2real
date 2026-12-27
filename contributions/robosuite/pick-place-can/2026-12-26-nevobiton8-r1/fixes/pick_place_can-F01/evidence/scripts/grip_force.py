"""grip_force.py EXPORT: motor force on a held box of several widths (GripperTester, box lifted), N per finger."""
import os, sys
import numpy as np, robosuite
from robosuite.models.grippers import GripperTester, PandaGripper
assert os.path.realpath(robosuite.__file__).startswith(os.path.realpath(sys.argv[1]))
for half in (0.003, 0.005, 0.010, 0.015, 0.020, 0.025):
    t = GripperTester(gripper=PandaGripper(), pos="0 0 0.3", quat="0 0 1 0", gripper_low_pos=-0.10, gripper_high_pos=0.01,
                      box_size=[0.02, half, 0.02], box_density=1000, step_time=700, render=False)
    t.start_simulation(); t.loop(total_iters=1, test_y=False)
    print(f"box {2000 * half:.0f} mm wide: motor force {np.abs(t.sim.data.actuator_force[t.gripper_actuator_ids]).round(1)} N, lifted {1e3 * t.object_height:.0f} mm")
