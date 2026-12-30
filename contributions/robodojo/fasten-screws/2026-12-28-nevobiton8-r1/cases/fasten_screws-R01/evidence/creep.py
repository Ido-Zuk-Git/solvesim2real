"""How well the thread holds in the replays, free and pushed.  For every nut on its bolt (axis within 3 mm, deeper than 1.8 mm, touching the bolt) each 0.2 s window is
sorted by the mean downward push of the fingers; printed per class: number of windows, seconds, total slip (descent beyond turning, eq. (6)), slip per second, windows with >= 1 mm of slip.
usage: creep.py LABEL=RUN[,RUN...] ..."""
import json, sys, numpy as np
C = [(-1e9, 1, "no push (< 1 N)"), (1, 20, "1-20 N"), (20, 100, "20-100 N"), (100, 300, "100-300 N"), (300, 1e9, "over 300 N")]; w = 50
for a in sys.argv[1:]:
    lab, runs = a.split("=", 1); T = {c[2]: [0, 0.0, 0] for c in C}
    for d in runs.split(","):
        D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; F = Z["nut_contact"]
        for i in range(3):
            P = Z[f"nut{i}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P[:, 3:]; z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3])))
            on = (np.hypot(*(P[:, :2] - b[:2]).T) < .003) & (z > 1.8) & (z < 45) & (F[:, i, 1, 3] > 0); down = -F[:, i, 2:6, 2].sum(1)
            for k in range(0, len(t) - w, w):
                if not on[k:k + w + 1].all(): continue
                s = (z[k + w] - z[k]) + (yaw[k + w] - yaw[k]) / 120; f = down[k:k + w].mean(); c = next(c[2] for c in C if c[0] <= f < c[1]); r = T[c]; r[0] += 1; r[1] += s; r[2] += s >= 1
    print(f"{lab} ({len(runs.split(','))} runs)")
    for c, (n, s, g) in T.items(): print(f"   {c:16s} {n:5d} windows = {n*.2:6.1f} s; slip {s:7.2f} mm in all" + (f" = {s/(n*.2):6.2f} mm/s" if n else "") + f"; windows with 1 mm or more: {g}")
