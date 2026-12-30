"""Table of the free nut and bolt test.  usage: bench_table.py BENCHDIR...   (reads every *.csv with its .log beside it; a log with a PhysX error is INVALID)
gone through = passed 4.5 mm deep while centred (< 1 mm off axis), upright (< 10 deg) and turned less than 30 deg (run_scene.py prints it; here taken from its RESULT line)."""
import glob, math, re, sys
NAME = {"as_shipped": "GPU, as shipped", "p_part1": "GPU, 1 partition", "f_iter192": "GPU, 192 iterations", "it255": "GPU, 255 iterations", "g_margin1mm": "GPU, margin 1 mm", "g2": "GPU, margin 2 mm", "h_iter192_margin1mm": "GPU, 192 iterations + 1 mm",
        "m2": "GPU, 192 iterations + 2 mm (settings)", "m3": "GPU, 192 iterations + 3 mm", "m5": "GPU, 192 iterations + 5 mm", "fp_iter192_part1": "GPU, 192 iterations + 1 partition", "gp_margin1mm_part1": "GPU, 1 mm + 1 partition", "k_all_gpu": "GPU, 192 iterations + 1 mm + 1 partition",
        "f_iter16": "GPU, 16 iterations set by hand", "f_iter32": "GPU, 32 iterations", "a_cpu": "CPU, as shipped (demo.diff)", "j_cpu_margin1mm": "CPU, margin 1 mm", "cpu_all": "CPU, 192 iterations + 1 mm"}
free, push, bad = {}, {}, 0
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d + "/*/*.log")):
        t = open(f, errors="replace").read(); m = re.search(r"unscrewed: (\d+) / (\d+)", t); n = f.split("/")[-1][:-4]
        if "PhysX error" in t or not m: bad += 1; print("INVALID", f); continue
        k, N = map(int, m.groups()); p = re.match(r"push(\d+)_(1ms_)?(.*)", n); seed = re.match(r"s(\d+)", f.split("/")[-2])
        if p: push.setdefault((p[3], p[2] or ""), {})[int(p[1])] = (k, N)
        else: free.setdefault(n, {})[int(seed[1])] = (k, N)
print(f"runs with a PhysX error: {bad}\n\nFREE: nuts released on the tip (0-1.5 mm off centre, 0-15 deg tilt, random), gravity only, 2 s, gone through / starts, per seed and in all")
for n in NAME:
    if n in free: r = free[n]; k, N = sum(v[0] for v in r.values()), sum(v[1] for v in r.values()); print(f"  {NAME[n]:42s} {k:3d} / {N:4d} = {100*k/N:4.1f} %   " + " ".join(f"s{s}:{v[0]}" for s, v in sorted(r.items())))
P = sorted({p for r in push.values() for p in r}); print("\nPUSHED: 24 upright nuts on the tip, constant force down for 1 s, gone through of 24\n  " + " " * 42 + "".join(f"{p:6d} N" for p in P))
for (n, ms) in sorted(push, key=lambda x: (list(NAME).index(x[0]), x[1])): print(f"  {NAME[n] + (', 1 ms step' if ms else ''):42s}" + "".join(f"{push[n, ms][p][0]:8d}" if p in push[n, ms] else "       -" for p in P))
def fisher(a, n, b, m):   # two-sided
    c = lambda k: math.comb(n, k) * math.comb(m, a + b - k) / math.comb(n + m, a + b); p0 = c(a); return sum(c(k) for k in range(max(0, a + b - m), min(n, a + b) + 1) if c(k) <= p0 * (1 + 1e-9))
S = set.intersection(*(set(free[n]) for n in ("as_shipped", "f_iter192", "g2", "m2", "a_cpu"))); T = {n: (sum(free[n][s][0] for s in S), sum(free[n][s][1] for s in S)) for n in ("as_shipped", "f_iter192", "g2", "m2", "a_cpu")}
print(f"\nsame starts for all five, seeds {sorted(S)}: " + ", ".join(f"{NAME[n]} {k}/{N}" for n, (k, N) in T.items()))
for a, b in (("as_shipped", "f_iter192"), ("as_shipped", "g2"), ("f_iter192", "m2"), ("g2", "m2"), ("m2", "a_cpu"), ("as_shipped", "m2")): print(f"  {NAME[a]} against {NAME[b]}: Fisher, two-sided, p = {fisher(*T[a], *T[b]):.2g}")
