"""scene_fixed.py --seed N --side without|with --without ROBOSUITE:ROBOCASA --with ROBOSUITE:ROBOCASA [--steps 120]: the scene (its own environment and controller,
cases/open_mixer/run.py, target variant) for a fixed number of control steps, so that both sides time the same number of physics steps. wall_s: the stepping only."""
import argparse, hashlib, json, os, resource, sys, time
for k in ("OMP", "OPENBLAS", "MKL", "NUMBA"): os.environ[k + "_NUM_THREADS"] = "1"
os.environ.setdefault("MUJOCO_GL", "disabled")
ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--steps", type=int, default=120)
for k in ("side", "without", "with"): ap.add_argument("--" + k, required=True)
a = vars(ap.parse_args()); sys.path[:0] = [os.path.abspath(p) for p in a[a["side"]].split(":")]
import importlib.util
import numpy as np
sp = importlib.util.spec_from_file_location("scene", "cases/open_mixer/run.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
with np.load(S.HERE / "inputs" / "target" / f"seed_{a['seed']:04d}.npz") as f: z = {k: f[k] for k in f.files}
env = S.make_env(a["seed"], "target", z); c = S.Follow(env, z); d = env.sim.data._data; h = hashlib.sha256(); t0 = time.perf_counter()
for _ in range(a["steps"]):
    env.step(c.action()); c.advance(); h.update(d.qpos.tobytes())
print(json.dumps(dict(seed=a["seed"], side=a["side"], steps=a["steps"], state_hash=h.hexdigest(), wall_s=round(time.perf_counter() - t0, 4), peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, head=float(env.stand_mixer._head_value))))
