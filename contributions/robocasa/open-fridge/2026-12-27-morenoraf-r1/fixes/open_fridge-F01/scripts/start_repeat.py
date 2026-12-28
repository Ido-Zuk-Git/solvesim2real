"""start_repeat.py TASK SEED: (PYTHONPATH=<export>) build a task once and print where its loose objects start; call it several times to see whether the start repeats."""
import hashlib, sys, numpy as np, robocasa, robosuite
from robosuite.controllers import load_composite_controller_config
t, s = sys.argv[1], int(sys.argv[2])
e = robosuite.make(t, robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"), has_renderer=False, has_offscreen_renderer=False,
    use_camera_obs=False, ignore_done=True, seed=s, obj_instance_split="pretrain", generative_textures=None, randomize_cameras=False, layout_ids=-2, style_ids=-2, translucent_robot=False)
e.reset(); m, d = e.sim.model._model, e.sim.data._data
q = np.concatenate([d.qpos[m.jnt_qposadr[j]:m.jnt_qposadr[j] + 3] for j in range(m.njnt) if m.jnt_type[j] == 0])
print("START", t, s, "free joints", np.round(q, 3).tolist()[:6])
