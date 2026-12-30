"""Slips (>= 2 mm in 0.2 s beyond the thread) while no finger touches the nut: the nut falls through the thread under its own weight.
usage: fall.py RUN_DIR ..."""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; F = Z["nut_contact"]; w = 50; n = 0
    for i in range(3):
        P = Z[f"nut{i}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P[:, 3:]; z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3])))
        tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0]**2 + q[:, 1]**2), -1, 1))); free = F[:, i, 2:6, 3].sum(1) == 0
        on = (np.hypot(*(P[:, :2] - b[:2]).T) < .003) & (z > 1.8); s = np.where(on[:-w] & on[w:], (z[w:] - z[:-w]) + (yaw[w:] - yaw[:-w]) / 120, 0)
        ok = np.array([free[k:k + w].all() for k in range(len(s))]) & (s >= 2); k = 0
        while k < len(ok):
            if not ok[k]: k += 1; continue
            j = k + int(np.argmax(np.where(ok[k:k + 100], s[k:k + 100], 0))); n += 1
            print(f"{d.split('/')[-1]} nut{i} t={t[j]:.2f}-{t[j+w]:.2f} s, no finger contact: depth {z[j]:.2f} -> {z[j+w]:.2f} mm, turned {-(yaw[j+w]-yaw[j]):+.1f} deg, tilt {tilt[j]:.1f} -> {tilt[j+w]:.1f} deg"); k = j + w
    print(f"{d.split('/')[-1]}: {n} falls")
