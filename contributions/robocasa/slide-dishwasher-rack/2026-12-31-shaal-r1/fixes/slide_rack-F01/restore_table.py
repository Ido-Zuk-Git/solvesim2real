"""restore_table.py AS_IS.json FIX.json OUT.md: the results of restore.py side by side."""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
K = ["flattened", "set_state", "same_time", "qpos_only", "stopped_state"]
o = ["Largest joint motion (rad) in 1 s of zero actions after a state was set, as is / with the fix; `*`: the arm is stopped.",
     "flattened, set_state: the state from before the stop; same_time: the same with the present time; qpos_only: only the arm's joints written; stopped_state: a state saved after the crossing.",
     "", "| robot | seed | stopped before | " + " | ".join(K) + " | rounding of a step (rad) | control steps whose stop pose is not the first one |", "|" + "---|" * (len(K) + 5)]
for x, y in zip(a, b):
    o.append(f"| {x['robot']} | {x['seed']} | {y['stopped']} | " + " | ".join(f"{x[k][0]} / {y[k][0]}{'*' if y[k][2] else ''}" for k in K) + f" | {y['noise']:.1e} | {y['stop_changed_in_roll']} |")
open(sys.argv[3], "w").write("\n".join(o) + "\n"); print("\n".join(o))
