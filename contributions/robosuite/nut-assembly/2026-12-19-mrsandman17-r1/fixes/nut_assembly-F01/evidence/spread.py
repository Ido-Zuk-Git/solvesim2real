"""One robosuite environment, two episodes, logging every physics step.
Usage: PYTHONPATH=<export> $PY spread.py ENV ROBOT[,ROBOT2] OUT.json
Episodes (seed 0, default controller, 20 Hz control, 2 ms physics):
  zero:   40 control steps of zero arm action (2 s)
  random: 200 control steps of uniform random actions in [-1, 1] (np.random.default_rng(0)), 10 s
Per episode: sha256 over qpos, qvel, ctrl after every physics step; per Panda-family robot the peak
|actuator_force| of its joint-5 motor (N m) and the time it is above 12 N m / at 12 N m (s)."""
import hashlib
import json
import sys
import time

import numpy as np
import robosuite as suite

env_name, robots, out_path = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
res = {"env": env_name, "robots": robots}
t_start = time.perf_counter()
for ep, n_steps in (("zero", 40), ("random", 200)):
    env = suite.make(env_name, robots=robots if len(robots) > 1 else robots[0], has_renderer=False,
                     has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, control_freq=20, seed=0)
    env.reset()
    m, d = env.sim.model._model, env.sim.data._data
    j5 = [i for i in range(m.nu) if m.actuator(i).name.endswith("torq_j5")]
    h = hashlib.sha256()
    taus = []

    def wrap(name):
        orig = getattr(env.sim, name)

        def w(*a, **k):
            r = orig(*a, **k)
            if name != "step1":
                h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes()); h.update(d.ctrl.tobytes())
                taus.append([float(d.actuator_force[i]) for i in j5])
            return r

        setattr(env.sim, name, w)

    for name in ("step", "step2"):
        wrap(name)
    rng = np.random.default_rng(0)
    for k in range(n_steps):
        a = np.zeros(env.action_dim) if ep == "zero" else rng.uniform(-1, 1, env.action_dim)
        env.step(a)
    t = np.abs(np.array(taus)) if j5 else np.zeros((1, 0))
    res[ep] = {
        "physics_steps": len(taus),
        "state_hash": h.hexdigest(),
        "j5_actuators": [m.actuator(i).name for i in j5],
        "peak_abs_tau5_Nm": [round(float(x), 4) for x in t.max(axis=0)],
        "time_over_12_s": [round(float(x), 3) for x in (t > 12.0 + 1e-9).sum(axis=0) * 0.002],
        "time_at_12_s": [round(float(x), 3) for x in (np.abs(t - 12.0) < 1e-9).sum(axis=0) * 0.002],
    }
    env.close()
res["script_wall_s"] = round(time.perf_counter() - t_start, 3)
json.dump(res, open(out_path, "w"), indent=1)
print(json.dumps(res))
