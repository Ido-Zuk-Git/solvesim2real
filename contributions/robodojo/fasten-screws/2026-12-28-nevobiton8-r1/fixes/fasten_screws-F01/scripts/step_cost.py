"""step_cost.py COST_DIR...   replay and own_controller of cost.py: time of the episode alone (run.json, timing.episode_s; start-up left out), without / with the fix"""
import json, statistics as st, sys
from pathlib import Path
for e in ("replay", "own_controller"):
    R = []
    for c in sys.argv[1:]:
        for i in range(40):
            try: a, b = (json.loads((Path(c) / "runs" / e / f"{s}{i}/run.json").read_text())["timing"]["episode_s"] for s in ("without", "with"))
            except (OSError, KeyError, ValueError): continue
            R.append(100 * b / a - 100); print(f"{e} {Path(c).name} {i}: {a} -> {b} s ({R[-1]:+.1f} %)")
    if R: print(f"{e}: median {st.median(R):+.1f} %, {len(R)} pairs")
