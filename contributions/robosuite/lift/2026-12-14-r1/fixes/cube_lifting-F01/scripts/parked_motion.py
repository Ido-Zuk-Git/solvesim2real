"""Positions and speeds of PickPlaceCan's objects every 100 env.steps of zero actions (return point 1: do the objects parked by
clear_objects come to rest?). usage: parked_motion.py (on an export; prints)"""
import numpy as np, robosuite as suite
env = suite.make("PickPlaceCan", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0)
env.reset(); m, d = env.sim.model, env.sim.data
for k in range(400):
    env.step(np.zeros(env.action_dim))
    if k % 100 == 99:
        for o in env.objects:
            j = env.sim.model.joint_name2id(o.joints[0]); a = m.jnt_dofadr[j]; q = m.jnt_qposadr[j]
            print(k, o.name, np.round(d.qpos[q:q+3], 3), "|v| %.2e |w| %.2e" % (np.linalg.norm(d.qvel[a:a+3]), np.linalg.norm(d.qvel[a+3:a+6])))
