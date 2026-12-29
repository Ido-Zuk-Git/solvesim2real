"""strength_table.py RET_DIR OUT.md: results of all 80 episodes as is, with the fix (65 Pa) and with the strong seal (150 Pa, at most 66.7 N at the edge); from run.json files."""
import glob, json, sys
R, T = sys.argv[1], {}
g = lambda p: json.load(open(p))["scene_metrics"]
for lab, sc in (("single door", "scene"), ("French doors", "french")):
    k = "single" if sc == "scene" else "french"
    for f in glob.glob(f"{R}/strong_{k}/{sc}/strong/*/run.json"):
        s = f.split("/")[-2]; T[lab, int(s[4:].split("_")[0])] = [g(f"{R}/flips_{k}/{sc}/{v}/{s}/run.json") for v in ("as_is", "fix")] + [g(f)]
assert len(T) == 80, len(T)
ok = lambda m: m["success"] >= 1
L = ["| scene | episodes | succeed as is | with the fix | with the strong seal | changed by the fix | changed by the strong seal | door never above 5 % open: as is / fix / strong |", "|---|---|---|---|---|---|---|---|"]
for lab in ("single door", "French doors", "both"):
    V = [v for (l, s), v in T.items() if lab in (l, "both")]
    ch = lambda i: f"{sum(ok(v[0]) and not ok(v[i]) for v in V)} to failure, {sum(ok(v[i]) and not ok(v[0]) for v in V)} to success"
    L.append(f"| {lab} | {len(V)} | " + " | ".join(str(sum(ok(v[i]) for v in V)) for i in (0, 1, 2)) + f" | {ch(1)} | {ch(2)} | " + " / ".join(str(sum(v[i]['door_open_frac'] < .05 for v in V)) for i in (0, 1, 2)) + " |")
for n, i, j in (("changed by the strong seal but not by the fix", 2, 1), ("changed by the fix but not by the strong seal", 1, 2)):
    L += ["", n + ": " + ", ".join(f"{l} {s}" for (l, s), v in sorted(T.items()) if ok(v[i]) != ok(v[0]) and ok(v[j]) == ok(v[0]))]
open(sys.argv[2], "w").write("\n".join(L) + "\n"); print("\n".join(L))
