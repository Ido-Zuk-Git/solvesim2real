"""two_versions.py POOLED_ZERO.json POOLED_AIR.json MIDDLE.json: flips of two nearly equal corrections (damping 0 and 0.00002) beside the same harmless changes."""
import json, math, sys
def fisher(f, n, g, m):
    k, t = f + g, math.comb(n + m, f + g)
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(f, min(n, k) + 1) if k - i <= m) / t
def rows(p):
    R, o = json.load(open(p))["results"], {}
    for r in (R if isinstance(R, list) else [dict(v, scene=s, seed=int(k)) for s, d in R.items() for k, v in d.items()]): o[(r["scene"], int(r["seed"]))] = r
    return o
Z, A, mid = rows(sys.argv[1]), rows(sys.argv[2]), set(rows(sys.argv[3]))
for name, keys in (("all 60 pairs", set(Z)), ("middle third", mid), ("first third", set(Z) - mid)):
    z = sum(Z[k]["fix"] != Z[k]["as_is"] for k in keys); a = sum(A[k]["fix"] != A[k]["as_is"] for k in keys)
    h = sum(Z[k][s] != Z[k]["as_is"] for k in keys for s in Z[k] if s.startswith("harmless")); n = len(keys)
    print(f"{name}: damping 0 flips {z}/{n}; 0.00002 flips {a}/{n}; both {z + a}/{2 * n} vs harmless {h}/{4 * n}, p = {fisher(z + a, 2 * n, h, 4 * n):.2f}; damping 0 and 0.00002 disagree on {sum(Z[k]['fix'] != A[k]['fix'] for k in keys)}/{n}")
