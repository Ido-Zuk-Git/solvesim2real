"""turns.py RUN...   the scene's own controller: per phase of the controller, how far nut 0 turned (tightening +) and went down, largest finger and bolt force"""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; P = Z["nut0_pose"]; q = P[:, 3:]; b = np.array(D["bolts_xy_top_m"]["bolt0"]); z = 8.6 - 1e3 * (P[:, 2] - b[2]); F = Z["nut_contact"][:, 0]
    yaw = np.degrees(np.unwrap(np.arctan2(2 * (q[:, 0] * q[:, 1] + q[:, 2] * q[:, 3]), 1 - 2 * (q[:, 1] ** 2 + q[:, 2] ** 2)))); tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0] ** 2 + q[:, 1] ** 2), -1, 1)))
    ph = D["phase_per_control_step"]; k = 0; print(d.split("/")[-1], "phase steps turned down depth tilt | finger max, bolt max")
    while k < len(ph):
        j = k
        while j < len(ph) and ph[j] == ph[k]: j += 1
        a, c = 10 * k, min(10 * j, len(z) - 1)
        if ph[k].startswith(("place", "turn", "leave")): print("  %-9s %3d %6.0f %5.2f %5.2f %4.1f | %5.0f %6.0f" % (ph[k], j - k, yaw[a] - yaw[c], z[c] - z[a], z[c], tilt[c], F[a:c, 2:6, 3].sum(1).max(), F[a:c, 1, 3].max()))
        k = j
