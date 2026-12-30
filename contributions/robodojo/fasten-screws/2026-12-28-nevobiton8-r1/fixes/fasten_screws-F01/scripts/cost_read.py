"""cost_read.py PAIRS.jsonl   the pairs a stopped cost.py saved, read with cost.py's own rule and functions"""
import json, math, sys, statistics as st
sys.path.insert(0, "pjl"); from cost import interval, pooled, side_of
D = {}
for l in open(sys.argv[1]):
    if l.strip(): d = json.loads(l); D.setdefault(d["env"], {})[d["pair"]] = d["got"]
X = {e: [math.log(g["with"]["wall_s"] / g["without"]["wall_s"]) for _, g in sorted(v.items())] for e, v in D.items()}; pc = lambda v: 100 * (math.exp(v) - 1); L = math.log(1.05)
print("| environment | pairs | without s | with s | difference | 98 % interval | rule | without MB | with MB |\n|---|---|---|---|---|---|---|---|---|")
for e, x in X.items():
    g = list(D[e].values()); m = lambda s, k: st.median([r[s][k] for r in g if r[s].get(k)] or [float('nan')]); lo, hi = interval(x); print(f"| {e} | {len(x)} | {m('without','wall_s'):.2f} | {m('with','wall_s'):.2f} | {pc(st.median(x)):+.1f} % | {pc(lo):+.1f} to {pc(hi):+.1f} % | {side_of(x, L) or 'open'} | {m('without','peak_rss_mb'):.0f} | {m('with','peak_rss_mb'):.0f} |")
p = pooled(X); lo, hi = interval(p); print(f"\nall together, {len(p)} pairs: {pc(st.median(p)):+.1f} % ({pc(lo):+.1f} to {pc(hi):+.1f} %) {side_of(p, L) or 'open'}\n\nby seed (difference in %):")
for e, x in X.items(): print(e, " ".join("%d:%s" % (s, "/".join("%+.1f" % pc(v) for v in x[s::10])) for s in range(min(10, len(x)))))
