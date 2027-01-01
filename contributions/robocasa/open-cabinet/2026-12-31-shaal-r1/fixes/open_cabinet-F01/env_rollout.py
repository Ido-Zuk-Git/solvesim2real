"""One RoboCasa (or robosuite) environment under seeded small random actions: time of the steps, state hash, metrics.
usage: env_rollout.py OUTDIR NAME SEED STEPS [SPLIT] [ROBOT]     (trees by PYTHONPATH); prints one JSON line"""
import hashlib, json, os, sys, time, resource
import mujoco, numpy as np, robosuite
out, name, seed, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
split, robot = (sys.argv[5:] + ["target"])[0], (sys.argv[6:] + ["PandaOmron"])[0]
if name in ("Lift", "Stack", "Door"):
    env = robosuite.make(name, robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=seed)
else:
    import robocasa
    from robocasa.utils import env_utils
    orig = robosuite.make
    robosuite.make = lambda **kw: orig(**{**kw, "has_offscreen_renderer": False, "use_camera_obs": False})
    env = env_utils.create_env(name, split=split, seed=seed, robots=robot)
np.random.seed(seed); env.reset()
m, d = env.sim.model._model, env.sim.data._data
rng = np.random.default_rng(seed); h = hashlib.sha256(); lo, hi = env.action_spec; warn = d.warning.number.copy(); worst = 0.0; succ = 0; a = np.zeros(len(lo))
t = time.perf_counter(); wall = 0.0
for k in range(n):
    if k % 10 == 0: a = 0.3 * rng.uniform(lo, hi)
    t = time.perf_counter(); env.step(a); wall += time.perf_counter() - t
    h.update(d.qpos.tobytes() + d.qvel.tobytes()); worst = max(worst, float(np.abs(d.qvel).max())); succ |= bool(env._check_success())
objs = [j for j in range(m.njnt) if m.jnt_type[j] == 0]
doors = {mujoco.mj_id2name(m, 3, j): round(float(np.degrees(abs(d.qpos[m.jnt_qposadr[j]]))), 2) for j in range(m.njnt) if (mujoco.mj_id2name(m, 3, j) or "").endswith("doorhinge")}
r = dict(name=name, seed=seed, wall_s=wall, steps=n * int(env.control_timestep / env.model_timestep + .5), state_hash=h.hexdigest(), nv=int(m.nv), nu=int(m.nu), nefc=int(d.nefc), success=int(succ), layout=getattr(env, "layout_id", None),
         max_qvel=round(worst, 2), warnings=int((d.warning.number - warn).sum()), doors=len(doors), doors_open=sum(v > 1 for v in doors.values()), energy_ok=bool(np.isfinite(d.qpos).all()), peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1048576 if sys.platform == "darwin" else 1024))
os.makedirs(out, exist_ok=True); json.dump(r, open(out + "/run.json", "w"), default=float); print(json.dumps(r, default=float)); env.close()
