"""Scene cost: wall_s and peak_rss_mb of runs/cost/<side>_s<seed>_r<rep>/run.json. Prints every value,
per-side medians, spread (min-max, and the median of the per-seed max-min across repeats), and the paired difference."""
import glob, json, os, re, statistics as st, sys
root = sys.argv[1]
V = {}
for p in sorted(glob.glob(os.path.join(root, "*", "run.json"))):
    side, s, r = re.match(r"(with|without)_s(\d+)_r(\d+)", os.path.basename(os.path.dirname(p))).groups()
    d = json.load(open(p))
    V[(side, int(s), int(r))] = (d["wall_s"], d["peak_rss_mb"], d["state_hash"][:10], d["scene_metrics"]["success"])
seeds = sorted({k[1] for k in V}); reps = sorted({k[2] for k in V})
print("| seed | rep | wall_s without | wall_s with | peak_rss_mb without | peak_rss_mb with | success w/o / w |")
print("|---|---|---|---|---|---|---|")
for s in seeds:
    for r in reps:
        a, b = V.get(("without", s, r)), V.get(("with", s, r))
        if a and b:
            print(f"| {s} | {r} | {a[0]:.2f} | {b[0]:.2f} | {a[1]:.1f} | {b[1]:.1f} | {a[3]:.0f} / {b[3]:.0f} |")
for i, name in ((0, "wall_s"), (1, "peak_rss_mb")):
    A = [v[i] for k, v in V.items() if k[0] == "without"]; B = [v[i] for k, v in V.items() if k[0] == "with"]
    pairs = [V[("with", s, r)][i] - V[("without", s, r)][i] for s in seeds for r in reps if ("with", s, r) in V and ("without", s, r) in V]
    spreadA = [max(V[("without", s, r)][i] for r in reps if ("without", s, r) in V) - min(V[("without", s, r)][i] for r in reps if ("without", s, r) in V) for s in seeds]
    print(f"\n{name}: n={len(A)}/{len(B)}  median without {st.median(A):.2f}  with {st.median(B):.2f}  "
          f"diff {100*(st.median(B)-st.median(A))/st.median(A):+.2f} %  | min-max without {min(A):.2f}-{max(A):.2f}, with {min(B):.2f}-{max(B):.2f}"
          f" | median paired diff {st.median(pairs):+.2f} ({100*st.median(pairs)/st.median(A):+.2f} %) | median per-seed spread of repeats (without) {st.median(spreadA):.2f}")
