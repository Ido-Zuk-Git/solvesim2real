"""pull_share.py LOG [N_ENVS]   from a run of pull logging (runs/f5pull.diff): share of the checks in which any environment has a pull above a threshold, held for HOLD checks"""
import re, sys, collections
t = open(sys.argv[1], errors="ignore").read(); D = collections.defaultdict(list); last = 0
for m in re.finditer(r"PULL (\d+) (\d+) ([\d.]+)", t): D[int(m[1]) // 10].append((float(m[3]), int(m[2])))
n = int(sys.argv[2]) if len(sys.argv) > 2 else max(D); print("checks", n, "with a part at a bolt", round(len(D) / n, 2))
for hold in (0, 1, 4):
    print("hold", hold, " ".join(f">{th} mm: {sum(any(max((p for p, _ in D.get(k - h, [])), default=0) > th for h in range(hold + 1)) for k in range(1, n + 1)) / n:.3f}" for th in (1, 2, 3, 4, 5, 7, 10)))
v = sorted(p for x in D.values() for p, _ in x if p > .3); print("pulls above 0.3 mm, quantiles 10..90 %:", [v[int(q * len(v))] for q in (.1, .3, .5, .7, .8, .9)] if v else None)
