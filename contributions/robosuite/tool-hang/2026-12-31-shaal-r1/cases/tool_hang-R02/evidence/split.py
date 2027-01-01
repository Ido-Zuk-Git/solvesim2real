"""split.py FLIPS.json: flips per change and per variant, and the one-sided Fisher p of the correction against the controls."""
import json, math, sys
D = json.load(open(sys.argv[1])); S = json.dumps(D["results"])
def fisher(f, n, g, m):
    k, t = f + g, math.comb(n + m, f + g)
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(f, min(n, k) + 1) if k - i <= m) / t
R = D["results"]; rows = {}
for sc, per in (R.items() if isinstance(R, dict) else [(r["scene"], r) for r in R]):
    if "as_is" in per: rows[(sc, per.get("seed"))] = per
    else:
        for seed, r in per.items(): rows[(sc, seed)] = r
def n(side, sc=None):
    k = [r for (s, _), r in rows.items() if sc in (None, s)]
    return sum(r[side] != r["as_is"] for r in k), len(k)
sides = [x for x in next(iter(rows.values())) if x not in ("as_is", "scene", "seed")]
for s in sides: print(s, "all %d/%d" % n(s), "demo %d/%d" % n(s, "demo"), "sampled %d/%d" % n(s, "sampled"))
f = n("fix")
for name, hs in (("damping +-5 %", ["harmless1", "harmless2"]), ("density +-5 %", ["harmless3", "harmless4"]), ("all four", sides[1:])):
    g = [sum(x) for x in zip(*(n(h) for h in hs))]; print(f"fix {f[0]}/{f[1]} vs {name} {g[0]}/{g[1]}: p = {fisher(*f, *g):.3f}")
anyh = {k for k, r in rows.items() if any(r[h] != r["as_is"] for h in sides[1:])}; fx = {k for k, r in rows.items() if r["fix"] != r["as_is"]}
print("seeds flipped by the fix:", len(fx), "of which also flipped by a harmless change:", len(fx & anyh), "| only by the fix:", sorted(fx - anyh))
