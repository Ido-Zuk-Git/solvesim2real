"""hashes.py EQUIVDIR CASE_FLIPS_DIR OUT.md: state hashes of the scene with the stand-in, with the real change and with the case's demo.diff"""
import json
import sys
from pathlib import Path

e, flips, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = ["| run | stand-in fix.diff (Isaac Lab) | send.diff (RoboDojo) | equal | same hash as the case's demo.diff run | success | depth mm |", "|---|---|---|---|---|---|---|"]
demo = {json.loads(p.read_text())["state_hash"] for p in flips.rglob("run.json")}
for p in sorted(e.glob("fix_*/run.json")):
    k = p.parent.name[4:]
    q = e / f"send_{k}" / "run.json"
    if not q.is_file():
        continue
    a, b = json.loads(p.read_text()), json.loads(q.read_text())
    rows.append(f"| {k} | {a['state_hash'][:16]} | {b['state_hash'][:16]} | {a['state_hash'] == b['state_hash']} | {a['state_hash'] in demo} | {b['scene_metrics']['success']} | {b['scene_metrics']['depth_mm']} |")
out.write_text("\n".join(rows) + "\n")
print(out.read_text())
