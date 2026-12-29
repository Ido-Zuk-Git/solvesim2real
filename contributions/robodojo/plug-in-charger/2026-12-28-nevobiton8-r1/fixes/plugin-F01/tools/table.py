"""table.py KIND DIR OUT.md: the runs of replays.sh (KIND replays), stacks.sh or slow.sh (KIND results) as a table"""
import json
import sys
from pathlib import Path

kind, d, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
r = {p.parent.name: json.loads(p.read_text()) for p in sorted(d.glob("*/run.json"))}
L = []
if kind == "replays":
    L += ["| task | gains | hand error at the end of a command, left: median / 95 % / max (mm) | right | largest joint error, left (rad) | support arm (Franka) hash | physics errors |", "|---|---|---|---|---|---|---|"]
    for k, x in r.items():
        t, side = k.rsplit("-", 1)
        f = lambda s: " / ".join(f"{x['result'][s]['hand_error_mm'][m]:.1f}" for m in ("median", "p95", "max"))  # noqa: E731
        L.append(f"| {t} | {'old' if side == 'without' else 'new'} | {f('left')} | {f('right')} | {x['result']['left']['joint_error_max_rad']} | {', '.join(v[:12] for v in x['support_arm_hash'].values()) or '-'} | {len(x['physx_errors'])} |")
else:
    L += ["| layout | gains | success | action steps | block offsets (mm) | height steps (mm) |", "|---|---|---|---|---|---|"]
    for k, x in sorted(r.items(), key=lambda i: (int(i[0].split("-")[0][1:]), i[0].endswith("with"))):
        n, side = k[1:].split("-")
        y = x["result"]
        L.append(f"| {n} | {'old' if side == 'without' else 'new'} | {y['success']} | {y['action_steps']} | {y.get('xy_offset_mm', '-')} | {y.get('z_steps_mm', '-')} |")
    for side, name in (("without", "old"), ("with", "new")):
        s = [x["result"]["success"] for k, x in r.items() if k.split("-")[1] == side]
        L.append(f"\n{name} gains: {sum(s)} of {len(s)} succeed")
out.write_text("\n".join(L) + "\n")
print(out.read_text())
