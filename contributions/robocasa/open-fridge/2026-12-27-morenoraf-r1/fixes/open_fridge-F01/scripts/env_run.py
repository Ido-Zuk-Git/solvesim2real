"""env_run.py TASK SEED STEPS OUTDIR: (PYTHONPATH=<export>) build a RoboCasa task as the scene does, take STEPS seeded random actions.
Writes run.json (wall_s: build + steps, hash, warnings) and state.npz (every model array, joint names, qpos per control step)."""
import hashlib, json, os, resource, sys, time
import numpy as np
task, seed, steps, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
os.makedirs(out, exist_ok=True)
import robocasa, robosuite  # noqa
from robosuite.controllers import load_composite_controller_config
t0 = time.perf_counter()
env = robosuite.make(task, robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"),
    has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=seed, obj_instance_split="pretrain",
    generative_textures=None, randomize_cameras=False, layout_ids=-2, style_ids=-2, translucent_robot=False)
env.reset()
t1 = time.perf_counter()
m, d = env.sim.model._model, env.sim.data._data
rng, h, Q = np.random.default_rng(seed), hashlib.sha256(), [d.qpos.copy()]
for _ in range(steps):
    env.step(np.clip(rng.normal(0, .5, env.action_dim), -1, 1)); h.update(d.qpos.tobytes() + d.qvel.tobytes()); Q.append(d.qpos.copy())
wall = time.perf_counter() - t0
A = {"m_" + k: np.array(getattr(m, k)) for k in dir(m) if isinstance(getattr(m, k, None), np.ndarray) and not k.startswith(("mesh_", "tex_", "bvh_", "_"))}
np.savez(out + "/state.npz", qpos=np.array(Q), joints=np.array([m.joint(j).name for j in range(m.njnt)]), bodies=np.array([m.body(b).name for b in range(m.nbody)]), **A)
fr = [(f.name, type(f).__name__) for f in env.fixtures.values() if "Fridge" in type(f).__name__]
r = dict(task=task, seed=seed, wall_s=round(wall, 3), build_s=round(t1 - t0, 2), peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1), state_hash=h.hexdigest(),
         layout=int(env.layout_id), fridges=fr, nu=int(m.nu), warnings=int(sum(w.number for w in d.warning)), success=bool(env._check_success()))
json.dump(r, open(out + "/run.json", "w")); print(json.dumps(r))
