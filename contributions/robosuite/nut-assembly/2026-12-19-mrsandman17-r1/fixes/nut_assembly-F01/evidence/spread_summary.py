"""Summarise runs/spread/rows.json: generality (hashes, joint-5 torque) and cost (wall, RSS) per config.
Usage: python3 spread_summary.py ROWS.json OUT.txt"""
import json, statistics as st, sys
rows = json.load(open(sys.argv[1])); L = []
cfgs = []
for r in rows:
    if (r["env"], r["robots"]) not in cfgs: cfgs.append((r["env"], r["robots"]))
L.append("GENERALITY (rep 0; hashes deterministic across reps checked below)")
L.append(f"{'env':18s} {'robots':14s} {'ep':6s} {'bit-identical':13s} {'peak|tau5| without':22s} {'t>12 without (s)':18s} {'peak|tau5| with':18s} {'t>12 with':10s}")
for env, rob in cfgs:
    sel = lambda side, rep=0: [r for r in rows if r["env"] == env and r["robots"] == rob and r["side"] == side and r["rep"] == rep][0]
    a, b = sel("without"), sel("with")
    for ep in ("zero", "random"):
        hs = {s: {r[ep]["state_hash"] for r in rows if r["env"] == env and r["robots"] == rob and r["side"] == s} for s in ("without", "with")}
        assert len(hs["without"]) == 1 and len(hs["with"]) == 1, (env, rob, ep, "nondeterministic")
        L.append(f"{env:18s} {rob:14s} {ep:6s} {str(a[ep]['state_hash'] == b[ep]['state_hash']):13s} {str(a[ep]['peak_abs_tau5_Nm']):22s} {str(a[ep]['time_over_12_s']):18s} {str(b[ep]['peak_abs_tau5_Nm']):18s} {str(b[ep]['time_over_12_s']):10s}")
L.append("")
L.append("COST (end-to-end process wall time and peak RSS, interleaved without/with, n reps each)")
L.append(f"{'env':18s} {'robots':14s} {'wall without med [min-max]':30s} {'wall with med [min-max]':30s} {'d%':7s} {'RSS without med [min-max]':30s} {'RSS with med [min-max]':30s} {'d%':6s}")
allw = {"without": [], "with": []}
for env, rob in cfgs:
    v = {s: [r for r in rows if r["env"] == env and r["robots"] == rob and r["side"] == s] for s in ("without", "with")}
    w = {s: [r["wall_s"] for r in v[s]] for s in v}; m = {s: [r["peak_rss_mb"] for r in v[s]] for s in v}
    for s in w: allw[s] += w[s]
    f = lambda x: f"{st.median(x):.3f} [{min(x):.3f}-{max(x):.3f}]"
    L.append(f"{env:18s} {rob:14s} {f(w['without']):30s} {f(w['with']):30s} {100*(st.median(w['with'])/st.median(w['without'])-1):+6.2f} {f(m['without']):30s} {f(m['with']):30s} {100*(st.median(m['with'])/st.median(m['without'])-1):+5.2f}")
    L.append("    wall without " + " ".join(f"{x:.3f}" for x in w["without"]) + " | with " + " ".join(f"{x:.3f}" for x in w["with"]))
    L.append("    rss  without " + " ".join(f"{x:.1f}" for x in m["without"]) + " | with " + " ".join(f"{x:.1f}" for x in m["with"]))
L.append(f"ALL configs: wall median without {st.median(allw['without']):.3f} s, with {st.median(allw['with']):.3f} s, {100*(st.median(allw['with'])/st.median(allw['without'])-1):+.2f} %")
open(sys.argv[2], "w").write("\n".join(L) + "\n"); print("\n".join(L))
