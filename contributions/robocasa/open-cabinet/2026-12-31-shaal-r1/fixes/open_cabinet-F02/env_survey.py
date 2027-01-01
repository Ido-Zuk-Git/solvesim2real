"""Environments and robots of robosuite under seeded random actions, grippers opening and closing. usage: env_survey.py OUT.json STEPS ENV:ROBOT[,ROBOT] ..."""
import hashlib, json, sys
import numpy as np, robosuite
res = {}
for a in sys.argv[3:]:
    e, r = a.split(":"); rb = r.split(","); kw = dict(env_configuration="opposed") if len(rb) > 1 else {}
    try:
        env = robosuite.make(e, robots=rb if len(rb) > 1 else rb[0], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0, horizon=10000, **kw)
        np.random.seed(0); env.reset(); m, d = env.sim.model._model, env.sim.data._data
        touch = sorted({" / ".join(sorted((m.geom(c.geom1).name, m.geom(c.geom2).name))) for c in d.contact[: d.ncon] if c.dist < -1e-4 and "gripper" in m.geom(c.geom1).name + m.geom(c.geom2).name})
        rng = np.random.default_rng(0); lo, hi = env.action_spec; h = hashlib.sha256(); v = 0; nc = 0; warn = d.warning.number.copy(); deep = 0
        for k in range(int(sys.argv[2])):
            if k % 10 == 0: u = 0.5 * rng.uniform(lo, hi)
            env.step(u); h.update(d.qpos.tobytes()); v = max(v, float(np.abs(d.qvel).max())); nc += d.ncon; deep = min(deep, *(float(c.dist) for c in d.contact[: d.ncon]), 0)
        res[a] = dict(hash=h.hexdigest()[:12], grippers=sorted({type(g).__name__ for x in env.robots for g in x.gripper.values()}), max_qvel=round(v, 1), warnings=int((d.warning.number - warn).sum()), contacts=round(nc / int(sys.argv[2]), 1), deepest_mm=round(1e3 * deep, 1), touching_at_reset=touch); env.close()
    except Exception as x: res[a] = dict(error=type(x).__name__ + ": " + str(x)[:120])
    print(a, json.dumps(res[a]), flush=True)
json.dump(res, open(sys.argv[1], "w"), indent=1)
