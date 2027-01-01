"""Doors that overlap a neighbour when shut: settle 1 s shut, then a torque on the hinge that grows 5 N m/s: the torque at which the door is 3 degrees further open.
usage: overlap_open.py LAYOUT:JOINT ...  (trees by PYTHONPATH)"""
import sys, mujoco, numpy as np, robosuite, robocasa
for spec in sys.argv[1:]:
    L, jn = spec.split(":"); L = int(L)
    env = robosuite.make("Kitchen", robots="PandaOmron", layout_ids=L, style_ids=L, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
    env.reset(); m, d = env.sim.model._model, env.sim.data._data; j = env.sim.model.joint_name2id(jn); q, v = m.jnt_qposadr[j], m.jnt_dofadr[j]; s = np.sign(m.jnt_range[j].sum())
    mujoco.mj_step(m, d, 500); a0 = np.degrees(s * d.qpos[q]); T = None; goal = max(a0, 0) + 3
    for k in range(6000):
        d.qfrc_applied[v] = s * k * m.opt.timestep * 5; mujoco.mj_step(m, d)
        if np.degrees(s * d.qpos[q]) > goal: T = k * m.opt.timestep * 5; break
    print("%-55s at rest %.2f deg, opens at %s N m" % (spec, a0, "%.1f" % T if T is not None else "> 60")); env.close()
