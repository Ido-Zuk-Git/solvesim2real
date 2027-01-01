"""env_run.py ENV SEED [STEPS] [OUT.json]: a RoboCasa task built as the scene builds its own (robosuite.make), STEPS control steps (default 40) of small seeded random arm
actions. Prints one JSON line: wall_s (stepping only), build_s, steps, state_hash, robocasa path, and per object: category, mass, distance moved, tilt;
the deepest object contact, solver warnings and whether the state stayed finite. Which robocasa: py.sh TREE."""
import contextlib, hashlib, json, resource, sys, time
import numpy as np
with contextlib.redirect_stdout(sys.stderr):
    import mujoco, robocasa

    name, seed = sys.argv[1], int(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    np.random.seed(seed); t0 = time.monotonic()
    import robosuite
    from robosuite.controllers import load_composite_controller_config
    env = robosuite.make(env_name=name, robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"), has_renderer=False,
        has_offscreen_renderer=False, ignore_done=True, use_object_obs=True, use_camera_obs=False, seed=seed, obj_instance_split="pretrain", translucent_robot=False)
    env.reset(); build = time.monotonic() - t0
m, d = env.sim.model._model, env.sim.data._data
ids = {k: env.obj_body_id[k] for k in env.objects}; p0 = {k: d.xpos[i].copy() for k, i in ids.items()}; z0 = {k: d.xmat[i].reshape(3, 3)[:, 2].copy() for k, i in ids.items()}
objb = {b for b in range(m.nbody) if m.body_rootid[b] in {m.body_rootid[i] for i in ids.values()}}
rng = np.random.default_rng(seed); lo, hi = env.action_spec; h = hashlib.sha256(); deep = 0.0; wall = 0.0
for t in range(n):
    a = 0.1 * rng.uniform(lo, hi); a[-1] = -1.0; t0 = time.monotonic(); env.step(a); wall += time.monotonic() - t0
    h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes())
    for c in range(d.ncon):
        g = d.contact.geom[c]
        if m.geom_bodyid[g[0]] in objb or m.geom_bodyid[g[1]] in objb: deep = min(deep, float(d.contact.dist[c]))
cats = {c["name"]: c.get("info", {}).get("cat") for c in env.object_cfgs}
obj = {k: dict(cat=cats.get(k), kg=round(float(m.body_subtreemass[i]), 4), moved_mm=round(1e3 * float(np.linalg.norm(d.xpos[i] - p0[k])), 1),
    tilt_deg=round(float(np.degrees(np.arccos(np.clip(z0[k] @ d.xmat[i].reshape(3, 3)[:, 2], -1, 1)))), 1)) for k, i in ids.items()}
r = dict(env=name, seed=seed, wall_s=wall, build_s=round(build, 2), steps=n * 25, state_hash=h.hexdigest(), peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, robocasa=robocasa.__file__, objects=obj,
    deepest_mm=round(1e3 * deep, 2), warnings=int(sum(w.number for w in d.warning)), finite=bool(np.isfinite(d.qpos).all()))
if len(sys.argv) > 4: json.dump(r, open(sys.argv[4], "w"), indent=1)
print(json.dumps(r))
