"""Every slip of >= 2 mm in 0.2 s of nuts on their bolts: how far, how much turning, and the vertical force of the fingers and of the bolt.
usage: push.py RUN_DIR ...   (forces: mean and largest |mean over 5 steps| in the window; down = negative)"""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; F = Z["nut_contact"]; w = 50
    for i in range(3):
        P = Z[f"nut{i}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P[:, 3:]; z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3])))
        tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0]**2 + q[:, 1]**2), -1, 1))); on = (np.hypot(*(P[:, :2] - b[:2]).T) < .003) & (z > 1.8)
        s = np.where(on[:-w] & on[w:], (z[w:] - z[:-w]) + (yaw[w:] - yaw[:-w]) / 120, 0); k = 0
        while k < len(s):
            if s[k] < 2: k += 1; continue
            j = k + int(np.argmax(s[k:k + 100])); sl = slice(j, j + w)
            m = lambda c: np.convolve(c, np.ones(5) / 5, "same"); fz = m(F[sl, i, 2:6, 2].sum(1)); bz = m(F[sl, i, 1, 2])
            print(f"{d.split('/')[-1]} nut{i} t={t[j]:.2f}-{t[j+w]:.2f}: depth {z[j]:.2f} -> {z[j+w]:.2f} mm, turned {-(yaw[j+w]-yaw[j]):+.1f} deg, slip {s[j]:.2f} mm, tilt max {tilt[sl].max():.1f}; fingers on nut Fz mean {fz.mean():.1f} N, peak down {fz.min():.1f}; bolt on nut Fz mean {bz.mean():.1f} N, peak up {bz.max():.1f}; bolt normal-force sum mean {F[sl,i,1,3].mean():.0f} N, points {F[sl,i,1,4].mean():.0f}")
            k = j + w
