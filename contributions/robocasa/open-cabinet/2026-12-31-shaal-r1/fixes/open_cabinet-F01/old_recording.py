"""A model saved before the fix, loaded by the fixed code (what the dataset tools do), and one saved with the fix, loaded again.
usage: old_recording.py save OUT.xml | old_recording.py load IN.xml       (OpenCabinet, target, seed 3; trees by PYTHONPATH)"""
import hashlib, json, sys, numpy as np, robosuite
from robocasa.utils import env_utils
orig = robosuite.make
robosuite.make = lambda **kw: orig(**{**kw, "has_offscreen_renderer": False, "use_camera_obs": False})
env = env_utils.create_env("OpenCabinet", split="target", seed=3); env.reset()
if sys.argv[1] == "save": (open(sys.argv[2], "w").write(env.sim.model.get_xml()), json.dump(env.get_ep_meta(), open(sys.argv[2] + ".json", "w"), default=float))
xml = open(sys.argv[2]).read(); env.set_ep_meta(json.load(open(sys.argv[2] + ".json"))); env.reset(); env.reset_from_xml_string(env.edit_model_xml(xml)); env.sim.reset(); env.sim.forward()
m, d = env.sim.model._model, env.sim.data._data; j = [i for i in range(m.njnt) if (env.sim.model.joint_id2name(i) or "").endswith("doorhinge")]
for i in j: d.qpos[m.jnt_qposadr[i]] = np.sign(m.jnt_range[i].sum()) * np.radians(15)
h = hashlib.sha256()
for k in range(40): env.step(np.zeros(env.action_dim)); h.update(d.qpos.tobytes() + d.qvel.tobytes())
print("RESULT", sys.argv[1], "nu", m.nu, "nexclude", m.nexclude, "doors open > 1 deg after 2 s: %d of %d" % (sum(abs(np.degrees(d.qpos[m.jnt_qposadr[i]])) > 1 for i in j), len(j)), h.hexdigest()[:16])
