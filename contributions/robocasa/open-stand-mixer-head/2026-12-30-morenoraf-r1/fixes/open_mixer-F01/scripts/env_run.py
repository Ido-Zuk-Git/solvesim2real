"""env_run.py --env NAME --seed N --side without|with --without ROBOSUITE:ROBOCASA --with ROBOSUITE:ROBOCASA --out DIR [--steps 100]
One environment (RoboCasa task, or robosuite task with --plain) for STEPS control steps of small random actions, seeded; no rendering.
Prints one JSON line: state_hash (qpos, qvel at every control step), steps, wall_s (the stepping only), peak_rss_mb, pins."""
import argparse, hashlib, json, os, resource, sys, time
for k in ("OMP", "OPENBLAS", "MKL", "NUMBA"): os.environ[k + "_NUM_THREADS"] = "1"
os.environ.setdefault("MUJOCO_GL", "disabled")
ap = argparse.ArgumentParser()
for k in ("env", "side", "without", "with", "out"): ap.add_argument("--" + k, required=k != "out")
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--steps", type=int, default=100); ap.add_argument("--plain", action="store_true")
a = vars(ap.parse_args()); sys.path[:0] = [os.path.abspath(p) for p in a[a["side"]].split(":")]
import numpy as np, robosuite
from robosuite.controllers import load_composite_controller_config
kw = dict(robots="PandaOmron")
if a["plain"]: kw = dict(robots="Panda")
else:
    import robocasa
    from robocasa.models.fixtures import counter
    counter.set = dict.fromkeys  # SCENE.md (not included), Determinism
    kw["controller_configs"] = load_composite_controller_config(controller=None, robot="PandaOmron")
    np.random.seed(a["seed"]); import random; random.seed(a["seed"])
env = robosuite.make(a["env"], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=a["seed"], **kw)
env.reset(); rng = np.random.default_rng(a["seed"]); h = hashlib.sha256(); d = env.sim.data._data
low, high = env.action_spec; t0 = time.perf_counter()
for _ in range(a["steps"]):
    act = rng.uniform(low, high) * 0.3
    if not a["plain"]: act[-1] = -1
    env.step(act); h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes())
w = time.perf_counter() - t0
mix = [f for f in getattr(env, "fixtures", {}).values() if type(f).__name__ == "StandMixer"]
print(json.dumps(dict(env=a["env"], seed=a["seed"], side=a["side"], state_hash=h.hexdigest(), steps=a["steps"], wall_s=round(w, 4),
    peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, mixers=[f._obj.get("name") + ":" + f.file.split("/")[-2] if hasattr(f, "file") else f.name for f in mix],
    head=[float(f._head_value) for f in mix], pins=int(env.sim.model._model.neq), pins_on=int(d.eq_active.sum()), finite=bool(np.isfinite(d.qpos).all()), warnings=int(sum(w.number for w in d.warning)))))
