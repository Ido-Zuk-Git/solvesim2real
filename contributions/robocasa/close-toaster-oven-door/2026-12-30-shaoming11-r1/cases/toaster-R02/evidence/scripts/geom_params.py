# Contact parameters, at reset, of the gripper's collision geoms and of every other collision geom they can touch.
# usage: PYTHONPATH=<export>:sim/robocasa-8471065f52d0 $PY -I? (no: needs PYTHONPATH) geom_params.py OUT.json SEED [SEED ...]
import json, sys
from collections import Counter

sys.path.insert(0, "cases/toaster")
import run as scene  # noqa: E402
import mujoco  # noqa: E402


class Stop(Exception):
    pass


out, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
res = {}
for seed in seeds:
    rec = {}

    def hook(env):
        m = env.sim.model._model
        name = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"#{g}"
        bname = lambda b: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) or f"#{b}"
        P = lambda g: dict(friction=[round(float(x), 6) for x in m.geom_friction[g]], condim=int(m.geom_condim[g]),
                           priority=int(m.geom_priority[g]), solmix=float(m.geom_solmix[g]),
                           solref=[float(x) for x in m.geom_solref[g]], solimp=[round(float(x), 6) for x in m.geom_solimp[g]],
                           margin=float(m.geom_margin[g]), gap=float(m.geom_gap[g]))
        grip = [g for g in range(m.ngeom) if name(g).startswith("gripper0_") and (m.geom_contype[g] or m.geom_conaffinity[g])]
        rec["gripper"] = {name(g): dict(P(g), contype=int(m.geom_contype[g]), conaffinity=int(m.geom_conaffinity[g])) for g in grip}
        oven = env.toaster_oven.name
        rec["oven"] = oven
        rec["door_body"] = f"{oven}_door"
        others = Counter()
        door = {}
        for g in range(m.ngeom):
            if g in grip or not (m.geom_contype[g] or m.geom_conaffinity[g]):
                continue
            if not any((m.geom_contype[g] & m.geom_conaffinity[h]) or (m.geom_contype[h] & m.geom_conaffinity[g]) for h in grip):
                continue
            p = P(g)
            key = json.dumps({k: p[k] for k in ("friction", "condim", "priority", "solmix", "solref", "solimp")}, sort_keys=True)
            others[key] += 1
            b = bname(m.geom_bodyid[g])
            if b.startswith(oven):
                door.setdefault(b, []).append(dict(p, geom=name(g)))
        rec["other_param_sets"] = {k: v for k, v in others.most_common()}
        rec["oven_geoms"] = {b: v for b, v in door.items()}
        rec["opt"] = dict(cone=int(m.opt.cone), impratio=float(m.opt.impratio), o_friction=[float(x) for x in m.opt.o_friction],
                          enableflags=int(m.opt.enableflags))
        raise Stop

    try:
        scene.run_episode(seed, model_hook=hook)
    except Stop:
        pass
    res[seed] = rec
    print(seed, rec["oven"], len(rec["other_param_sets"]), flush=True)
json.dump(res, open(out, "w"), indent=1)
