"""summary.py FORCES_AS_IS FORCES_CORRECTED FLIPS_ALL FLIPS_MIDDLE OUT.json FORCES_CORRECTED_EVERY_STEP: the numbers quoted in case.md and explanation.html."""
import json, sys
import numpy as np
A, K = (json.load(open(f)) for f in sys.argv[1:3]); r = {}
g = lambda R, k: np.array([x[k] for x in R["rows"]]); t, x, v, F = (g(A, k) for k in ("t", "opening", "speed", "pull"))
b, m = A["damping"], A["moving_mass"]; r.update(damping=b, moving_mass_kg=m)
f = (x > .5) & (x < 36) & (t > 8.7); r["as_is_first_36mm"] = dict(t0=t[f][0], t1=t[f][-1], pull_median=float(np.median(F[f])), pull_max=float(F[f].max()), pull_mean=float(F[f].mean()), work_J=float(np.trapezoid(F[f], x[f]) / 1e3), speed_median_mm_s=float(np.median(v[f])))
e = (x > .5) & (t > 8.7) & (np.arange(len(x)) <= x.argmax()); one = e & (g(A, "normal1") < .01) & (g(A, "normal2") > .01)
r["as_is_pull"] = dict(samples=int(e.sum()), only_finger2=int(one.sum()), pull_median=float(np.median(F[e])), pull_max=float(F[e].max()), pull_p95=float(np.percentile(F[e], 95)), speed_median=float(np.median(v[e])), speed_max=float(v[e].max()), damper_max=float(b * v[e].max() / 1e3))
w = (t >= 9.5) & (t <= 10.5); T = t[w][-1] - t[w][0]
r["balance_9.5_10.5"] = dict(mean_pull=float(np.trapezoid(F[w], t[w]) / T), mean_damper=float(b * (x[w][-1] - x[w][0]) / T / 1e3), mean_inertia=float(m * (v[w][-1] - v[w][0]) / T / 1e3))
K1 = json.load(open(sys.argv[6])); kt, kx, kF, k1, k2, ku = (g(K1, k) for k in ("t", "opening", "pull", "normal1", "normal2", "use2")); q = (kt > 8.6) & (kF > 0)
i = np.flatnonzero(q)[kF[q].argmax()]; r["corrected_grip"] = dict(max_pull=float(kF[i]), at=float(kt[i]), normal2=float(k2[i]), friction2=float(g(K1, "tangent2")[i]), use2=float(ku[i]), max_opening_mm=float(kx.max()), max_opening_after_grip_mm=float(kx[kt > 8.6].max()), steps_above_14_6=int(((kF > 14.6) & (kt > 8.6)).sum()), last_contact=float(kt[(k1 + k2) > .01].max()))
for n, p in (("all", sys.argv[3]), ("middle", sys.argv[4])):
    R = json.load(open(p)); r["flips_" + n] = dict(line=R["line"], p=R["p"], flipped=[(y["scene"], y["seed"]) for y in R["results"] if y["as_is"] != y["fix"]])
R = json.load(open(sys.argv[3]))["results"]; c = [y for y in R if y["scene"] == "respawn" or y["seed"] > 9]
r["pairs_not_used_to_settle"] = dict(pairs=len(c), flips=sum(y["as_is"] != y["fix"] for y in c), harmless=sum((y["as_is"] != y["harmless1"]) + (y["as_is"] != y["harmless2"]) for y in c), as_is_success=sum(y["as_is"] for y in c))
r["as_is_max_opening_mm"], r["corrected_max_opening_mm"] = A["max_opening_mm"], K["max_opening_mm"]
json.dump(r, open(sys.argv[5], "w"), indent=1); print(json.dumps(r, indent=1))
