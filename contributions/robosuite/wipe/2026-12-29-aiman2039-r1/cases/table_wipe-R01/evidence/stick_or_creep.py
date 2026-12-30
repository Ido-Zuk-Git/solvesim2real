"""stick_or_creep.py OUT.md WORKDIR DEMO.diff BASE.diff VARIANT@SEEDS [VARIANT@SEEDS ...]: how each corrected run fails.

Runs each seed with the correction and with the log, measures the pad on the table, then deletes the log (120 MB each).
Phase 1 = wiping (scene's own label).  In a window of 1 s the pad is `at rest` when it moves less than 0.2 mm.  The cut lies in the
gap of the data: pads held by friction drift by 0.02 to 0.08 mm in 1 s (the soft contact of the engine), sliding ones move more than 0.3 mm.
Class: `sticks` when it is at rest in at least 90 % of the wiping time, `creeps` when in less than 10 %, else `both`.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "sim/tools/lib")
import numpy as np
import rlr_log

out, work, demo, base = sys.argv[1:5]
rows = []
for spec in sys.argv[5:]:
    variant, seeds = spec.split("@")
    for seed in seeds.split(","):
        d = Path(work) / f"{variant}_{seed}"
        subprocess.run(["sim/tools/run.py", "--seed", seed, "--variant", variant, "--out", str(d), "--base", base, "--diff", demo],
                       check=True, stdout=subprocess.DEVNULL)
        met = json.loads((d / "run.json").read_text())["scene_metrics"]
        L = rlr_log.Log(str(d))
        table = L.names["geom"].index("table_collision")
        on = (L.contact_geom1 == table) | (L.contact_geom2 == table)
        press = np.bincount(L.contact_slot[on], L.contact_force[on, 0], L.T)
        fr = L.contact_frame[on].reshape(-1, 3, 3)
        sign = np.where(L.contact_geom1[on] == table, 1.0, -1.0)
        fw = np.einsum("nij,ni->nj", fr, L.contact_force[on, :3]) * sign[:, None]
        drag = np.hypot(*(np.bincount(L.contact_slot[on], fw[:, k], L.T) for k in (0, 1)))
        b = L.names["key_bodies"].index("gripper0_right_wiping_gripper")
        xy = L.body_xpos[:, b, :2]
        w = (L.phase == 1) & (press > 0.5)
        n = 500  # 1 s of 2 ms steps
        win = [j for j in range(0, L.T - n, 50) if w[j:j + n].mean() > 0.9]
        moved = np.array([1e3 * np.linalg.norm(xy[j + n] - xy[j]) for j in win])
        rest = float((moved < 0.2).mean()) if len(win) else float("nan")
        path = 1e3 * np.linalg.norm(np.diff(xy, axis=0)[w[1:]], axis=1).sum()
        cls = "sticks" if rest >= 0.9 else "creeps" if rest < 0.1 else "both"
        rows.append((variant, seed, met["marks_left"], met["end_reason"], 100 * rest, float(np.median(moved)), float(np.percentile(moved, 90)),
                     path, float(np.median(press[w])), float(np.median(drag[w] / press[w])), cls))
        print(rows[-1], flush=True)
        shutil.rmtree(d / "log")
c = {k: sum(r[-1] == k for r in rows) for k in ("sticks", "creeps", "both")}
t = ["# How the corrected runs fail (evidence/stick_or_creep.py)", "",
     "Speeds are distance moved in 1 s windows. `sticks`: under 0.2 mm/s in at least 90 % of the wiping time; `creeps`: in under 10 %; `both`: between.", "",
     f"{len(rows)} runs: " + ", ".join(f"{v} {k}" for k, v in c.items()), "",
     "| layout | seed | marks left | end | time at rest % | median speed mm/s | 90th pct speed mm/s | path mm | median press N | friction/press | class |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
t += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]:.0f} | {r[5]:.2f} | {r[6]:.2f} | {r[7]:.0f} | {r[8]:.1f} | {r[9]:.2f} | {r[10]} |" for r in rows]
Path(out).write_text("\n".join(t) + "\n")
