"""A model saved by one version and loaded by another, as recorded demonstrations are replayed. usage: old_model.py save|load FILE.xml   -> hash of 100 random control steps in Lift"""
import hashlib, sys
import numpy as np, robosuite
env = robosuite.make("Lift", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0, hard_reset=False); np.random.seed(0); env.reset()
if sys.argv[1] == "save": open(sys.argv[2], "w").write(env.sim.model.get_xml())
env.reset_from_xml_string(env.edit_model_xml(open(sys.argv[2]).read())); env.sim.reset()
m, d = env.sim.model._model, env.sim.data._data; rng = np.random.default_rng(0); h = hashlib.sha256(); d.qpos[:] = m.qpos0; d.qvel[:] = 0
q = [m.joint("robot0_joint%d" % i).qposadr[0] for i in range(1, 8)]; d.qpos[q] = [0, np.pi / 16, 0, -np.pi / 2 - np.pi / 3, 0, np.pi - 0.2, np.pi / 4]; env.sim.forward()
for k in range(2500):
    if k % 250 == 0: u = rng.uniform(-1, 1, m.nu); u[-2:] = rng.choice([[0.04, -0.04], [0, 0]])
    d.ctrl[:] = u; env.sim.step(); h.update(d.qpos.tobytes())
print(sys.argv[1], sys.argv[2].split("/")[-1], "finger geoms", sum("finger" in m.geom(i).name and "collision" in m.geom(i).name for i in range(m.ngeom)), h.hexdigest()[:12]); env.close()
