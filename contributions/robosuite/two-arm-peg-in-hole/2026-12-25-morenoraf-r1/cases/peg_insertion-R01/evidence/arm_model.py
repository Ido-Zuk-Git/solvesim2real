"""arm_model.py OUT.md ARMFIX_DIR SCOUT_FLIPS_JSON: friction correction on top of a more realistic Panda arm (seeds 0-9)."""
import json, sys
out, d, sc = sys.argv[1:]
base = {r["seed"]: r for r in json.load(open(sc))["results"] if r["scene"] == "panda"}
rows = ["Panda, seeds 0-9. arm only: joint 5 limit 12 Nm and measured link and rotor inertia (candidates C02 + C03, Scout's run); arm + friction: the same plus demo.diff.", "",
        "| seed | as is | arm only | arm + friction 0.5 |", "|---|---|---|---|"]
n = [0, 0, 0]
for s in range(10):
    v = [base[s]["as_is"], base[s]["fix"], json.load(open(f"{d}/fix{s}/run.json"))["scene_metrics"]["success"] >= 1]
    n = [a + bool(b) for a, b in zip(n, v)]
    rows.append(f"| {s} | " + " | ".join("success" if x else "failure" for x in v) + " |")
rows.append(f"| total | {n[0]}/10 | {n[1]}/10 | {n[2]}/10 |")
open(out, "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
