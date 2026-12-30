"""slip_state.py RUN...   (runs of a96dbg.diff) iteration switching of each nut, in seconds of the log, and the slips >= 2 mm in 0.2 s with the state at that time"""
import json, re, sys, numpy as np
for d in sys.argv[1:]:
    t = open(d + "/stdout.log", errors="ignore").read(); st = 0; ev = {}
    for m in re.finditer(r"\[92m(\d+) / \d+|ITERS \S*/(\S+) (\S+)", t):
        if m[1]: st = int(m[1])
        else: ev.setdefault(m[2], []).append((round(st * .04, 2), m[3] != "None"))
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); print(d.split("/")[-1], {k: v for k, v in D.items() if "nut" in k and k != "arrays"})
    for k, v in ev.items(): print("  ", k, " ".join(f"{a}{'+' if b else '-'}" for a, b in v))
    for i in range(3):
        P = Z[f"nut{i}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P[:, 3:]; z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); on = (np.hypot(*(P[:, :2] - b[:2]).T) < .004) & (z > 1.5)
        e = z + yaw / 120; s = np.where(on[50:] & on[:-50], e[50:] - e[:-50], 0); k = 0
        while k < len(s):
            if s[k] >= 2: j = k + int(np.argmax(s[k:k + 50])); f = Z["nut_contact"][j:j + 50, i, 2:6, 3].sum(1); dz = np.diff(z[j:j + 51]); print(f"   nut{i} slip {s[j]:.1f} mm t={Z['time'][j]:.2f}; fastest at {Z['time'][j + int(dz.argmax())]:.2f}, gripper force sum median {np.median(f):.0f} N"); k = j + 50
            else: k += 1
