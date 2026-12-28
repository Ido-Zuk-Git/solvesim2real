"""envs.py SIDE OUT.json [--shard I N | --one ENV ROBOTS CONFIG SEED STEPS]   (run with $PY; exports from runs/exports.json, SIDE = without | with)

Without --one: every robosuite environment, with several robots, on the export of SIDE.  Per environment: sha256 of all geom frictions, the
friction of peg and plate if there are any, the pairs of wood-textured bodies that can touch and their friction, and the sha256 of the
qpos/qvel trajectory under seeded random actions.  Run with PYTHONHASHSEED=0: NutAssemblySingle and PickPlaceSingle choose their object from
list(<set of str>), so without it they differ from process to process even with a seed.  With --one: one timed run (for cost.py); prints wall_s and peak_rss_mb."""
import hashlib, itertools, json, os, resource, sys, time
from pathlib import Path
side, out, *rest = sys.argv[1:]
sys.path.insert(0, json.load(open(Path(__file__).resolve().parent.parent / "runs/exports.json"))[side])
import mujoco, numpy as np, robosuite

SINGLE = ["Lift", "Stack", "NutAssembly", "NutAssemblySingle", "NutAssemblySquare", "NutAssemblyRound", "PickPlace", "PickPlaceSingle",
          "PickPlaceMilk", "PickPlaceBread", "PickPlaceCereal", "PickPlaceCan", "Door", "Wipe", "ToolHang"]
TWO = ["TwoArmLift", "TwoArmPegInHole", "TwoArmHandover", "TwoArmTransport"]
CASES = [(e, r, None) for e in SINGLE for r in ("Panda", "Sawyer")]
CASES += [(e, f"{r},{r}", "opposed") for e in TWO for r in ("Panda", "Sawyer")]
CASES += [("TwoArmPegInHole", "Panda,Panda", "parallel"), ("TwoArmPegInHole", "UR5e,IIWA", "opposed"), ("TwoArmPegInHole", "Baxter", "single-robot"),
          ("TwoArmLift", "Baxter", "single-robot")]

def make(e, r, c, seed, horizon):
    r = r.split(","); kw = {} if c is None else {"env_configuration": c}
    return robosuite.make(e, robots=r if len(r) > 1 else r[0], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False,
                          seed=seed, horizon=horizon, ignore_done=True, **kw)

def roll(env, seed, n):
    env.reset(); rng = np.random.default_rng(seed); lo, hi = env.action_spec; h = hashlib.sha256(); touch = 0
    for _ in range(n):
        env.step(rng.uniform(lo, hi)); h.update(env.sim.data._data.qpos.tobytes() + env.sim.data._data.qvel.tobytes())
        g = lambda i: env.sim.model._model.geom(i).name
        touch += any({"peg_g0"} & {g(c.geom1), g(c.geom2)} and any(x.startswith("hole_g") for x in (g(c.geom1), g(c.geom2)))
                     for c in env.sim.data._data.contact) if "Peg" in type(env).__name__ else 0
    return h.hexdigest()[:16], touch

def wood_pairs(m):
    wood = {}
    for g in range(m.ngeom):
        if m.geom_matid[g] >= 0:
            for t in np.atleast_1d(m.mat_texid[m.geom_matid[g]]):
                if t >= 0 and "wood" in m.texture(int(t)).name.lower(): wood[m.geom_bodyid[g]] = m.texture(int(t)).name
    col = {b: [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and (m.geom_contype[g] or m.geom_conaffinity[g])] for b in wood}
    res = []
    for a, b in itertools.combinations(sorted(wood), 2):
        mu = {float(max(m.geom_friction[i, 0], m.geom_friction[j, 0])) for i in col[a] for j in col[b]
              if (m.geom_contype[i] & m.geom_conaffinity[j]) or (m.geom_contype[j] & m.geom_conaffinity[i])}
        if mu and m.body_weldid[a] != m.body_weldid[b]: res.append([m.body(a).name, m.body(b).name, sorted(mu)])
    return res

if rest[:1] == ["--one"]:
    e, r, c, seed, n = rest[1:]
    env = make(e, r, None if c == "-" else c, int(seed), int(n)); env.reset()
    t = time.perf_counter(); roll(env, int(seed), int(n)); w = time.perf_counter() - t
    print(json.dumps({"wall_s": w, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024})); raise SystemExit
res = {}
if rest[:1] == ["--shard"]: CASES = CASES[int(rest[1])::int(rest[2])]
for e, r, c in [x for x in CASES if x[0] in os.environ.get("ONLY", x[0]).split(",")]:
    try:
        env = make(e, r, c, 0, 1000); env.reset(); m = env.sim.model._model
        fr = {m.geom(i).name: m.geom_friction[i].tolist() for i in range(m.ngeom) if m.geom(i).name in ("peg_g0", "hole_g0", "hole_g1", "hole_g2", "hole_g3")}
        traj, touch = roll(env, 0, 60)
        res[f"{e} {r} {c or ''}".strip()] = dict(friction_sha=hashlib.sha256(m.geom_friction.tobytes()).hexdigest()[:16], traj=traj, peg_plate_contact_steps=touch, peg_plate=fr, wood_pairs=wood_pairs(m))
        env.close()
    except Exception as x:
        res[f"{e} {r} {c or ''}".strip()] = dict(error=f"{type(x).__name__}: {x}"[:300])
    print(e, r, c, json.dumps(res[f"{e} {r} {c or ''}".strip()])[:300], flush=True)
json.dump(res, open(out, "w"), indent=1)
