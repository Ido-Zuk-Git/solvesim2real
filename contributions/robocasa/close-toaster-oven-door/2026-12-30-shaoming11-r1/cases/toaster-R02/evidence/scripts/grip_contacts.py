# Which geoms the gripper touches during an episode, and how hard: per (gripper geom, other body) the number of physics
# steps in contact, the normal impulse, the peak normal force, the share of steps at the friction cone limit, and the
# friction coefficient MuJoCo used for the pair (contact.friction[0]).
# usage: PYTHONPATH=<export>:sim/robocasa-8471065f52d0 $PY grip_contacts.py OUT.json SEED [SEED ...]
import json, sys

sys.path.insert(0, "cases/toaster")
import numpy as np  # noqa: E402
import mujoco  # noqa: E402
import run as scene  # noqa: E402

out, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
res = {}
for seed in seeds:
    agg = {}
    st = {}

    def hook(env):
        m = env.sim.model._model
        st["m"], st["d"] = m, env.sim.data._data
        st["gn"] = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"#{g}" for g in range(m.ngeom)]
        st["bn"] = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) or f"#{b}" for b in range(m.nbody)]

    def on_step(env, k, phase):
        m, d, gn, bn = st["m"], st["d"], st["gn"], st["bn"]
        f6 = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]
            a, b = c.geom1, c.geom2
            ga, gb = gn[a].startswith("gripper0_"), gn[b].startswith("gripper0_")
            if ga == gb:
                continue
            g, o = (a, b) if ga else (b, a)
            key = f"{gn[g]} | {bn[m.geom_bodyid[o]]} | {gn[o]}"
            mujoco.mj_contactForce(m, d, i, f6)
            fn, ft = f6[0], float(np.hypot(f6[1], f6[2]))
            r = agg.setdefault(key, dict(steps=0, impulse_Ns=0.0, fn_max=0.0, at_limit=0, mu=float(c.friction[0]),
                                         condim=int(c.dim), solref=[float(x) for x in c.solref], t_first=float(d.time), t_last=0.0))
            r["steps"] += 1
            r["impulse_Ns"] += fn * m.opt.timestep
            r["fn_max"] = max(r["fn_max"], fn)
            r["at_limit"] += int(fn > 1e-6 and ft >= 0.99 * c.friction[0] * fn)
            r["t_last"] = float(d.time)

    metrics = scene.run_episode(seed, on_step=on_step, model_hook=hook)
    res[seed] = dict(success=metrics["success"], state_hash=metrics["state_hash"], door_norm_end=metrics["door_norm_end"],
                     contacts=dict(sorted(agg.items(), key=lambda kv: -kv[1]["impulse_Ns"])))
    print(seed, metrics["success"], metrics["state_hash"][:12], len(agg), flush=True)
    json.dump(res, open(out, "w"), indent=1)
