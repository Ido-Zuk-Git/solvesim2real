"""spin.py LABEL OUT.csv: the wrench of the loaded simulator alone in air (no gravity, no contact), set spinning at 5 rad/s about its y axis
(across the handle, in the plane of the rings, so that the handle moves broadside); spin every 0.05 s for 2 s."""
import sys
import mujoco, numpy as np, robosuite
env = robosuite.make("ToolHang", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
env.reset(); m = env.sim.model._model; d = mujoco.MjData(m); d.qpos[:] = env.sim.data.qpos
m.geom_contype[:] = 0; m.geom_conaffinity[:] = 0; m.opt.gravity[:] = 0
v = m.jnt_dofadr[m.joint("tool_joint0").id]; d.qvel[v + 4] = 5.0; rows = ["t_s,spin_rad_s"]
for k in range(1001):
    if k % 25 == 0: rows.append(f"{d.time:.3f},{d.qvel[v + 4]:.5f}")
    mujoco.mj_step(m, d)
open(sys.argv[2], "w").write("\n".join(rows) + "\n"); print(sys.argv[1], "damping", m.dof_damping[v + 4], "spin after 2 s", rows[-1].split(",")[1])
