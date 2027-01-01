"""A RoboCasa kitchen saved by one version and loaded by another through robocasa's own playback_dataset.reset_to. usage: replay_kitchen.py save|load|load_nometa|load_direct PREFIX TASK [LIMIT_S]
load_nometa leaves out the episode's metadata (reset_to then builds another random kitchen); load_direct gives the model to reset_from_xml_string in the same kitchen, without metadata. After LIMIT_S seconds (default 60) the script prints where it is and exits."""
import faulthandler, hashlib, json, sys, time
import numpy as np, robocasa
from robocasa.utils.env_utils import create_env
from robocasa.scripts.dataset_scripts.playback_dataset import reset_to
mode, p, task = sys.argv[1:4]; env = create_env(task, split="target", seed=3); env.reset()
if mode == "save":
    json.dump(dict(model=env.sim.model.get_xml(), ep_meta=json.dumps(env.get_ep_meta())), open(p + ".json", "w")); np.save(p + ".npy", env.sim.get_state().flatten())
s = json.load(open(p + ".json")); s["states"] = np.load(p + ".npy")
if mode == "load_nometa": del s["ep_meta"]
faulthandler.dump_traceback_later(float(sys.argv[4]) if len(sys.argv) > 4 else 60, exit=True); t0 = time.time()
if mode == "load_direct":
    env.reset_from_xml_string(env.edit_model_xml(s["model"])); env.sim.reset(); env.sim.set_state_from_flattened(s["states"]); env.sim.forward()
else: reset_to(env, s)
t1 = time.time() - t0
m, d = env.sim.model._model, env.sim.data._data; h = hashlib.sha256(); rng = np.random.default_rng(1)
n = sum("finger" in m.geom(i).name and "collision" in m.geom(i).name for i in range(m.ngeom))
for k in range(300): env.sim.step(); h.update(d.qpos.tobytes())
for k in range(20): env.step(0.3 * rng.uniform(-1, 1, env.action_dim)); h.update(d.qpos.tobytes())
faulthandler.cancel_dump_traceback_later(); print("RESULT", mode, task, "finger geoms", n, h.hexdigest()[:12], "loaded in %.1f s" % t1)
