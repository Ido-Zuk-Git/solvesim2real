"""side_effects.py OUT.md FLIPDIR...: medians (min to max) of the scene's metrics as is and with the fix, from flip.py run folders"""
import json
import statistics as st
import sys
from pathlib import Path

keys = ["marks_wiped", "end_time_s", "press_force_median_N", "press_force_max_N", "pad_tilt_max_deg", "force_over_60N_steps", "episode_return"]
rows = ["# Side effects (scripts/side_effects.py)", "", "median (min to max)", "", "| test | side | runs | end reasons | " + " | ".join(keys) + " |",
        "|---|---|---|---|" + "---|" * len(keys)]
for d in map(Path, sys.argv[2:]):
    for side in ("as_is", "fix"):
        r = [json.loads(p.read_text())["scene_metrics"] for p in sorted(d.rglob("run.json")) if side in str(p.relative_to(d)).replace("-", "_")]
        ends = {e: sum(x["end_reason"] == e for x in r) for e in sorted({x["end_reason"] for x in r})}
        cells = [f"{st.median(v):.3g} ({min(v):.3g} to {max(v):.3g})" for v in ([x[k] for x in r] for k in keys)]
        rows.append(f"| {d.name} | {side} | {len(r)} | {ends} | " + " | ".join(cells) + " |")
Path(sys.argv[1]).write_text("\n".join(rows) + "\n")
print("\n".join(rows))
