"""What happened in each flipped seed: as is and corrected side by side, from logged runs.
usage: flipped.py OUT.json OUT.md RUNSDIR NAME [NAME ...]      (runs RUNSDIR/<NAME>_as_is and RUNSDIR/<NAME>_corrected)
parted: first time the doors differ by more than 5 deg.  narrowest: smallest opening while finger and handle touch, before the
runs part or within 1 s after.  hang: longest time a finger still presses the handle (> 5 N) after the hand was told to open."""
import json
import sys
from pathlib import Path

from run_grip import series

out, md, root, names = sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4:]
res, lines = {}, ["| seed | side | doors at the end (deg) | runs part at (s) | narrowest grip (mm) | bar width (mm) | longest hang after the open command (s) | largest finger force (N) |", "|---|---|---|---|---|---|---|---|"]
for n in names:
    S = {k: series(root / f"{n}_{k}") for k in ("as_is", "corrected")}
    a, c = S["as_is"]["rows"], S["corrected"]["rows"]
    part = next((x["t"] for x, y in zip(a, c) if max(abs(p - q) for p, q in zip(x["door"], y["door"])) > 5), None)
    res[n] = dict(parted_s=part)
    for k, rows in (("as_is", a), ("corrected", c)):
        grip = [r["opening"] for r in rows if r["N"] > 2 and r["command"] == 0 and (part is None or r["t"] < part + 1)]
        hang = best = 0.0
        t_open = None
        for p, r in zip(rows, rows[1:]):
            if r["command"] > 5 and p["command"] <= 5:
                t_open = r["t"]
            if r["command"] <= 5:
                t_open = None
            if t_open is not None and r["N"] > 5 and r["opening"] < 60:
                best = max(best, r["t"] - t_open)
        d = dict(door_end=rows[-1]["door"], narrowest_mm=min(grip) if grip else None, bar_mm=[round(2 * x, 1) for x in S[k]["bar_radius_mm"]],
                 hang_s=round(best, 2), largest_finger_force_N=S[k]["largest_finger_force_N"], share=S[k]["share_of_normal_impulse"])
        res[n][k] = d
        lines.append(f"| {n} | {k.replace('_', ' ')} | {', '.join('%.0f' % x for x in d['door_end'])} | {part} | {d['narrowest_mm']} | {', '.join(map(str, d['bar_mm']))} | {d['hang_s']} | {d['largest_finger_force_N']:.0f} |")
Path(out).write_text(json.dumps(res, indent=1))
Path(md).write_text("\n".join(lines) + "\n")
print("\n".join(lines))
