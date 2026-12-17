"""Bootstrap 95 % CI of the scene run-time difference (runs/cost): median of paired % differences and difference
of side medians. Usage: python3 cost_ci.py RUNS_COST_DIR"""
import glob, json, os, random, re, statistics as st, sys
V = {}
for p in glob.glob(os.path.join(sys.argv[1], "*", "run.json")):
    side, s, r = re.search(r"(with|without)_s(\d+)_r(\d+)", p).groups()
    V[(side, int(s), int(r))] = json.load(open(p))["wall_s"]
keys = sorted({(k[1], k[2]) for k in V})
pairs = [100 * (V[("with",) + k] - V[("without",) + k]) / V[("without",) + k] for k in keys]
random.seed(0)
bs = sorted(st.median(random.choices(pairs, k=len(pairs))) for _ in range(5000))
print(f"paired % differences n={len(pairs)}: median {st.median(pairs):+.2f} %, bootstrap 95 % CI {bs[125]:+.2f} .. {bs[-126]:+.2f} %")
A = [v for k, v in V.items() if k[0] == "without"]; B = [v for k, v in V.items() if k[0] == "with"]
bs2 = sorted(100 * (st.median(random.choices(B, k=len(B))) - st.median(random.choices(A, k=len(A)))) / st.median(A) for _ in range(5000))
print(f"difference of side medians {100 * (st.median(B) - st.median(A)) / st.median(A):+.2f} %, bootstrap 95 % CI {bs2[125]:+.2f} .. {bs2[-126]:+.2f} %")
