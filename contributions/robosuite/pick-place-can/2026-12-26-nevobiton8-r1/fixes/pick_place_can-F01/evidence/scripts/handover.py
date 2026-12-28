"""handover.py EXPORT [SEEDS=20]: TwoArmHandover with prehensile=False starts with the hammer in the hand (Baxter with Franka hands;
with two Pandas this option crashes upstream): opening and hammer height relative to the hand in the first second."""
import os, sys
import numpy as np, robosuite
assert os.path.realpath(robosuite.__file__).startswith(os.path.realpath(sys.argv[1]))
fell = []
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
for s in range(N):
    env = robosuite.make("TwoArmHandover", robots="Baxter", env_configuration="single-robot", gripper_types="PandaGripper", prehensile=False, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=s)
    env.reset()
    z = lambda: float(env.sim.data.body_xpos[env.hammer_body_id][2] - env.sim.data.site_xpos[env.robots[0].eef_site_id["right"]][2]) * 1e3
    i = env.robots[0]._ref_gripper_joint_pos_indexes["right"]
    z0, w = z(), [float(np.ptp(env.sim.data.qpos[i])) * 1e3]
    a = np.zeros(env.action_dim)
    for p, (b, e) in env.robots[0].composite_controller._action_split_indexes.items():
        if p.endswith("gripper"): a[b:e] = 1
    for _ in range(20):
        env.step(a); w.append(float(np.ptp(env.sim.data.qpos[i])) * 1e3)
    print(f"seed {s}: hammer to hand height {z0:.1f} -> {z():.1f} mm; opening {w[0]:.1f}, max {max(w):.1f}, end {w[-1]:.1f} mm")
    fell.append(z() - z0 < -100)
    env.close()
print(f"dropped: {sum(fell)} of {len(fell)}, seeds {[i for i, x in enumerate(fell) if x]}")
