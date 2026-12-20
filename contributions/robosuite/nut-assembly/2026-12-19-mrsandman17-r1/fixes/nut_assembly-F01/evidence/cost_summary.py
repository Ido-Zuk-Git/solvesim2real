"""Summarise the scene cost runs (runs/cost/{without,with}_s<seed>_r<rep>/run.json).
Usage: python3 cost_summary.py COSTDIR OUT.txt"""
import glob, json, os, re, statistics as st, sys
v = {"without": {}, "with": {}}
for p in sorted(glob.glob(sys.argv[1] + "/*/run.json")):
    side, s, r = re.match(r"(without|with)_s(\d+)_r(\d+)", os.path.basename(os.path.dirname(p))).groups()
    j = json.load(open(p)); v[side].setdefault(int(s), []).append((int(r), j["wall_s"], j["peak_rss_mb"], j["state_hash"], j["matches_baseline"], j["scene_metrics"]["nuts_on_pegs"]))
L = ["seed | wall_s without (r1 r2 r3) | wall_s with | peak_rss_mb without | peak_rss_mb with | matches_baseline without/with | nuts without/with | hash stable"]
for s in sorted(v["without"]):
    a, b = sorted(v["without"][s]), sorted(v["with"][s])
    L.append(f"{s} | {' '.join(str(x[1]) for x in a)} | {' '.join(str(x[1]) for x in b)} | {' '.join(str(x[2]) for x in a)} | {' '.join(str(x[2]) for x in b)} | {a[0][4]}/{b[0][4]} | {a[0][5]}/{b[0][5]} | {len({x[3] for x in a}) == 1 and len({x[3] for x in b}) == 1}")
for k, name in ((1, "wall_s"), (2, "peak_rss_mb")):
    A = [x[k] for s in v["without"] for x in v["without"][s]]; B = [x[k] for s in v["with"] for x in v["with"][s]]
    L.append(f"{name}: without median {st.median(A):.3f} [min {min(A)}, max {max(A)}] n={len(A)}; with median {st.median(B):.3f} [min {min(B)}, max {max(B)}] n={len(B)}; diff {100*(st.median(B)/st.median(A)-1):+.2f} %")
    # per-seed paired: ratio of per-seed medians
    R = [st.median([x[k] for x in v["with"][s]]) / st.median([x[k] for x in v["without"][s]]) for s in v["without"]]
    L.append(f"  per-seed median ratio with/without: median {100*(st.median(R)-1):+.2f} %, range [{100*(min(R)-1):+.2f}, {100*(max(R)-1):+.2f}] %")
    sp = [100 * (max(x[k] for x in v[side][s]) / min(x[k] for x in v[side][s]) - 1) for side in v for s in v[side]]
    L.append(f"  noise: spread (max/min-1) of repeats of the same seed and side: median {st.median(sp):.2f} %, max {max(sp):.2f} %")
open(sys.argv[2], "w").write("\n".join(L) + "\n"); print("\n".join(L))
