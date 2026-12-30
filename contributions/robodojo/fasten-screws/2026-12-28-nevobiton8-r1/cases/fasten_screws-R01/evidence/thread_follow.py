"""Does the corrected thread still work as a thread?  Descent against turning while a nut is screwed down (upright, on the bolt, deeper than 3 mm).
usage: thread_follow.py RUN_DIR ..."""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); P = Z["nut0_pose"]; b = np.array(D["bolts_xy_top_m"]["bolt0"]); q = P[:, 3:]
    z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0]**2 + q[:, 1]**2), -1, 1)))
    on = (np.hypot(*(P[:, :2] - b[:2]).T) < .001) & (z > 3) & (tilt < 3); k = np.flatnonzero(on); T = (yaw[k[0]] - yaw[k]); A = np.polyfit(T / 360, z[k], 1); res = z[k] - np.polyval(A, T / 360)
    print(f"{d.split('/')[-1]}: turned {T[-1]:.0f} deg, went down {z[k[-1]]-z[k[0]]:.2f} mm (thread: {T[-1]/120:.2f} mm); fitted lead {A[0]:.3f} mm per turn, largest departure {np.abs(res).max():.2f} mm")
