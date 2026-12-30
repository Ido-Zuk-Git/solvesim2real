"""multi_steps.py COST_DIR...   the runs with 4 environments of cost.py: ms per control step without start-up, without / with the fix, and the share of steps with 64 iterations"""
import json, math, re, statistics as st, sys
from pathlib import Path
R = []; print("| run | layouts | ms/step without | with | difference | steps at 64 iterations | the check, ms/step |\n|---|---|---|---|---|---|---|")
for c in sys.argv[1:]:
    p = Path(c) / "runs/replay_4_envs"
    for i in range(40):
        try: a, b = (json.loads(re.search(r"MULTI (\{.*\})", (p / f"{s}{i}/log.txt").read_text())[1]) for s in ("without", "with"))
        except (OSError, TypeError): continue
        R.append(b["ms_per_step"] / a["ms_per_step"]); print(f"| {Path(c).name} {i} | {a['layouts']} | {a['ms_per_step']} | {b['ms_per_step']} | {100 * R[-1] - 100:+.1f} % | {100 * b['scene_32']:.0f} % | {b['update_ms_per_step']} |")
print(f"\nmedian {100 * st.median(R) - 100:+.1f} %, {len(R)} pairs")
