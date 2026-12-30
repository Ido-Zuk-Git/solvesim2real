"""button_force.py OUT.json: push-button mixers alone (built as in bare_lock.py): how far the button goes in 1 s under 2, 5, 10, 20, 40 N, what it touches,
and the share of its travel at which the pin lets go. Shows which trigger share every button can reach. PYTHONPATH as bare_lock.py."""
import json, os, sys
OUT = sys.argv[1]; sys.argv = sys.argv[:1] + [os.devnull] + sys.argv[2:]
os.environ["SHARD"] = "99/100"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bare_lock as B, mujoco, numpy as np
out = {}
for k in (k for k in B.reg if k.startswith("StandMixer")):
    f, env = B.build(k)
    if not len(f.equality): continue
    m, d = env.sim.model._model, env.sim.data._data; r = {}
    for N in (2, 5, 10, 20, 40):
        _, qb, act, _ = B.run(f, env, 1.0, None, lambda t: float(N))
        g = {tuple(sorted((m.body(m.geom_bodyid[c.geom1]).name, m.body(m.geom_bodyid[c.geom2]).name))) for c in d.contact}
        r[N] = dict(min_frac=float(qb[100:].min()), end_frac=float(qb[-1]), pin_end=int(act[-1]), contacts=[list(x) for x in g if any("button" in y for y in x)])
    out[k] = r; print(k, {n: (round(v["min_frac"], 2), round(v["end_frac"], 2), v["pin_end"]) for n, v in r.items()}, r[5]["contacts"], flush=True)
json.dump(out, open(OUT, "w"), indent=1)
