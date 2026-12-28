"""envs.py --env NAME --seed N --out DIR [--robot R] [--steps 100]: another environment under small random arm commands.
Run it with sim/tools/pyrun.py (and side.py to pick the RoboCasa clone).  Writes DIR/run.json (state hash, wall_s from the start of this
script, peak_rss_mb, solver warnings, lever angles) and DIR/q.npz (qpos of every control step, joint names)."""
import argparse, time
T0 = time.perf_counter()
import hashlib, json, os, random, resource, sys
import numpy as np, robosuite
from robosuite.controllers import load_composite_controller_config
p = argparse.ArgumentParser(); p.add_argument("--env"); p.add_argument("--seed", type=int); p.add_argument("--out"); p.add_argument("--robot"); p.add_argument("--steps", type=int, default=100)
a = p.parse_args(); random.seed(a.seed); np.random.seed(a.seed); os.makedirs(a.out, exist_ok=True)
kitchen = a.env not in ("Lift", "Door", "NutAssembly", "Stack"); robot = a.robot or ("PandaOmron" if kitchen else "Panda"); kw = dict(seed=a.seed); rc = None
if kitchen:
    import robocasa; rc = robocasa.__file__
    from robocasa.models.fixtures import counter
    counter.set = dict.fromkeys   # as the scene does: keeps the object sampler deterministic
    kw.update(layout_and_style_ids=[(a.seed % 10 + 1, a.seed % 10 + 1)], translucent_robot=False)
env = robosuite.make(env_name=a.env, robots=robot, controller_configs=load_composite_controller_config(controller=None, robot=robot),
                     has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, control_freq=20, **kw)
env.reset(); m, d = env.sim.model._model, env.sim.data._data
rng = np.random.default_rng(a.seed); lo, hi = env.action_spec; h = hashlib.sha256(); Q = [d.qpos.copy()]
t1 = time.perf_counter()
for _ in range(a.steps):
    env.step(np.clip(rng.uniform(-0.3, 0.3, len(lo)), lo, hi)); h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes()); Q.append(d.qpos.copy())
t2 = time.perf_counter()
names = [None] * m.nq
for j in range(m.njnt):
    q0 = m.jnt_qposadr[j]; q1 = m.jnt_qposadr[j + 1] if j + 1 < m.njnt else m.nq
    for i in range(q0, q1): names[i] = m.joint(j).name
lever = {n: [float(Q[0][i]), float(Q[-1][i])] for i, n in enumerate(names) if n.endswith(("_handle_joint", "_handle_temp_joint"))}
r = dict(env=a.env, seed=a.seed, robot=robot, robocasa=rc, state_hash=h.hexdigest(), lever=lever, warnings=int(sum(w.number for w in d.warning)),
         success=bool(env._check_success()), step_s=t2 - t1, wall_s=time.perf_counter() - T0,
         peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024))
np.savez_compressed(a.out + "/q.npz", q=np.array(Q), names=np.array(names))
json.dump(r, open(a.out + "/run.json", "w"), indent=1); print(json.dumps(r))
