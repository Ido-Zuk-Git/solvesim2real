"""stand_in_table.py OUT.md LABEL=STAND_IN_RUN.json=SEND_RUN.json ...: state hashes of runs with fix.diff and with send.diff"""
import json, sys
from pathlib import Path
L = ["| run | stand-in fix.diff (Isaac Lab) | send.diff (RoboDojo) | equal |", "|---|---|---|---|"]
for x in sys.argv[2:]:
    n, a, b = x.split("="); a, b = (json.loads(Path(p).read_text())["state_hash"] for p in (a, b))
    L.append(f"| {n} | {a[:16]} | {b[:16]} | {a == b} |")
Path(sys.argv[1]).write_text("\n".join(L) + "\n"); print("\n".join(L))
