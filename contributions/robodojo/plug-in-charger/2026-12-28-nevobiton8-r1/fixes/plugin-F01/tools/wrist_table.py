"""wrist_table.py OUT.md COLUMN=DIR ...: joint_err_max_rad of rv_run.py runs named <task>-<version> as a table; COLUMN=DIR:version"""
import json, sys
from pathlib import Path
cols = [(c.split("=")[0], *c.split("=")[1].split(":")) for c in sys.argv[2:]]
L = ["| task, arm | joint | " + " | ".join(c[0] for c in cols) + " |", "|---" * (len(cols) + 2) + "|"]
for t, a in (("insert_key", "right"), ("insert_key", "left"), ("play_Xylophone", "left")):
    r = [Path(d) / f"{t}-{v}" / "run.json" for _, d, v in cols]
    r = [json.loads(p.read_text())["joint_err_max_rad"][a] if p.is_file() else None for p in r]
    for j in range(6):
        L.append(f"| {t} {a} | {j + 1} | " + " | ".join(f"{x[j]:.3f}" if x else "-" for x in r) + " |")
Path(sys.argv[1]).write_text("\n".join(L) + "\n"); print("\n".join(L))
