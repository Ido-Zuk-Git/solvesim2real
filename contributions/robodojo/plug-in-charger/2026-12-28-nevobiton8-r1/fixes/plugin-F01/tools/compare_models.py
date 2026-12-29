"""compare_models.py MODELSDIR OUT.md: every value of the compiled joint drives, stand-in against send.diff and against the old gains"""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
r = {k: json.loads((d / k / "run.json").read_text()) for k in ("stand_in", "send", "old")}
L = [f"stand-in and send.diff: all compiled values equal: {r['stand_in']['gains'] == r['send']['gains'] and r['stand_in']['drives'] == r['send']['drives']}; state hash equal: {r['stand_in']['state_hash'] == r['send']['state_hash']}", "",
     "| arm | quantity | old | send.diff |", "|---|---|---|---|"]
for a, g in r["send"]["gains"].items():
    for q in ("stiffness", "damping", "armature", "max_force", "max_velocity"):
        o, n = r["old"]["gains"][a][q], g[q]
        L.append(f"| {a} ({g['robot']}) | {q} | {[round(x, 4) for x in o]} | {'same' if o == n else [round(x, 4) for x in n]} |")
Path(sys.argv[2]).write_text("\n".join(L) + "\n")
print("\n".join(L))
