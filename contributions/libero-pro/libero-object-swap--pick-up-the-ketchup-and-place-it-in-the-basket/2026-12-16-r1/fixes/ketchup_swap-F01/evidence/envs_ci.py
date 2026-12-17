"""Per-config paired run-time differences (wall_s and sim_s) with bootstrap 95 % CI of the median, pooling the
given driver.py jsonl files (pairs = same cfg, same file, same rep). Usage: python3 envs_ci.py A.jsonl [B.jsonl ...]"""
import json, random, statistics as st, sys
from collections import defaultdict
P = defaultdict(dict)
for i, f in enumerate(sys.argv[1:]):
    for ln in open(f):
        d = json.loads(ln)
        P[(d["cfg"], i, d["rep"])][d["side"]] = d
random.seed(0)
by = defaultdict(lambda: {"wall_s": [], "sim_s": [], "same": True})
for (cfg, i, r), s in P.items():
    if "with" in s and "without" in s and "error" not in s["with"] and "error" not in s["without"]:
        for k in ("wall_s", "sim_s"):
            by[cfg][k].append(100 * (s["with"][k] - s["without"][k]) / s["without"][k])
        by[cfg]["same"] &= s["with"]["state_hash"] == s["without"]["state_hash"]
print("| config | fix active | pairs | wall_s paired diff median [95 % CI] % | sim_s paired diff median [95 % CI] % |")
print("|---|---|---|---|---|")
for cfg, d in by.items():
    out = []
    for k in ("wall_s", "sim_s"):
        x = d[k]; bs = sorted(st.median(random.choices(x, k=len(x))) for _ in range(4000))
        out.append(f"{st.median(x):+.1f} [{bs[100]:+.1f} .. {bs[-101]:+.1f}]")
    print(f"| {cfg} | {'no' if d['same'] else 'yes'} | {len(d['wall_s'])} | {out[0]} | {out[1]} |")
