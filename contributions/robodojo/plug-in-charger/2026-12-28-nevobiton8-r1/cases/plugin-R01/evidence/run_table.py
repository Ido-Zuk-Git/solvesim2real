"""One line per run: result and where the charger ended. Usage: run_table.py OUT.md LABEL=RUNDIR [LABEL=RUNDIR ...]"""
import json
import sys

out = ["| gains | seed | result | depth_mm | offset x, y (mm) | tilt (deg) |", "|---|---|---|---|---|---|"]
for a in sys.argv[2:]:
    label, d = a.split("=", 1)
    r = json.load(open(d + "/run.json"))
    m = r["scene_metrics"]
    out.append(f"| {label} | {r['seed']} | {'success' if m['success'] >= 1 else 'failure'} | {m['depth_mm']:.1f} | {m['offset_x_mm']:.1f}, {m['offset_y_mm']:.1f} | {m['tilt_deg']:.1f} |")
open(sys.argv[1], "w").write("\n".join(out) + "\n")
print("\n".join(out))
