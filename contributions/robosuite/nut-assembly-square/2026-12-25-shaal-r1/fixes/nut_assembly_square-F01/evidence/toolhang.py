"""toolhang.py : ToolHang, Panda. Which geoms touch at rest, and the tool spun flat on the table: how far it turns before it stops."""
import mujoco, numpy as np, robosuite as rs, logging, collections; logging.disable(logging.CRITICAL)
env = rs.make("ToolHang", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0); env.reset()
m, d = env.sim.model._model, env.sim.data._data
print("friction of tool_hole1_hc_0, tool_handle_g0:", m.geom("tool_hole1_hc_0").friction, m.geom("tool_handle_g0").friction, rs.__file__.split("/")[-3][-16:])
for _ in range(500): mujoco.mj_step(m, d)
C = collections.Counter((m.geom(c.geom1).name.rstrip("0123456789"), m.geom(c.geom2).name.rstrip("0123456789"), c.dim, round(c.friction[2], 4)) for c in d.contact[:d.ncon] if "tool" in m.geom(c.geom1).name + m.geom(c.geom2).name)
print("contacts of the tool at rest (geoms, condim, torsional):", dict(C))
b = m.body("tool_root").id; j = m.body_dofadr[b]; q = m.jnt_qposadr[m.body_jntadr[b]]
R0 = d.xmat[b].reshape(3, 3).copy(); w = R0.T @ [0, 0, 6.0]; d.qvel[j + 3:j + 6] = w; a = 0.0
for _ in range(1000): mujoco.mj_step(m, d); a += (d.xmat[b].reshape(3, 3) @ d.qvel[j + 3:j + 6])[2] * m.opt.timestep
print(f"spun at 6 rad/s: turned {np.degrees(a):.2f} deg")
