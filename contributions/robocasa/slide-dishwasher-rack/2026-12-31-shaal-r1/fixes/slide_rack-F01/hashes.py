"""hashes.py FLIPS_DIR OUT.md: state hash of the demo and the fix, seed by seed, from the run.json files of flip.py."""
import glob, json, os, sys
rows, eq, n, untouched = ["| scene | seed | fix equals demo | fix equals as is | success as is -> fix |", "|---|---|---|---|---|"], 0, 0, []
def find(d, sc, side, name):
    p = glob.glob(f"{d}/{sc}/{side}/{name}/run.json") + glob.glob(f"{d}/{sc}/{side}/{name}.json")
    return json.load(open(p[0])) if p else None
d = sys.argv[1]
for sc in ("slide_rack", "target"):
    for name in sorted(os.listdir(f"{d}/{sc}/fix")):
        name = name.removesuffix(".json")
        a, b, c = (find(d, sc, s, name) for s in ("as_is", "demo", "fix"))
        if not (a and b and c):
            continue
        n += 1; same = b["state_hash"] == c["state_hash"]; eq += same
        if a["state_hash"] == c["state_hash"]: untouched.append(f"{sc} {c['seed']}")
        rows.append(f"| {sc} | {c['seed']} | {same} | {a['state_hash'] == c['state_hash']} | {a['scene_metrics']['success']} -> {c['scene_metrics']['success']} |")
rows.append(f"\n{eq} of {n} seeds: fix and demo have equal state hashes. Never stopped (equal to as is): {', '.join(untouched) or 'none'}")
open(sys.argv[2], "w").write("\n".join(rows) + "\n"); print(rows[-1])
