"""wedge_share.py RUN...   offline, per control step: share of the time in which a nut at a bolt (outline + 20 mm) is tilted > 8 deg and moved more than X mm since the last check; and for each slip the state of that signal in the checks before and during it"""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"][::10]; S = {}; ev = []
    for i in range(3):
        P0 = Z[f"nut{i}_pose"]; P = P0[::10]; q = P[:, 3:]; tilt = np.degrees(np.arccos(np.clip(np.abs(1 - 2 * (q[:, 0] ** 2 + q[:, 1] ** 2)), -1, 1))); mv = np.r_[0, 1e3 * np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1)]
        near = np.zeros(len(P), bool)
        for b in D["bolts_xy_top_m"].values():
            near |= np.linalg.norm(np.c_[np.maximum(np.abs(P[:, :2] - np.array(b)[:2]) - .012, 0), np.maximum(P[:, 2] + .001 - b[2], 0)], axis=1) < .0295
        for x in (.1, .3, 1): S.setdefault(x, []).append(near & (tilt > 8) & (mv > x))
        S.setdefault("tilt", []).append(near & (tilt > 8)); S.setdefault("free", []).append(near & (tilt > 8) & (mv > .1) & (Z["nut_contact"][::10, i, 2:6, 3].sum(1) == 0))
        b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P0[:, 3:]; z = 8.6 - 1e3 * (P0[:, 2] - b[2]); r = 1e3 * np.hypot(*(P0[:, :2] - b[:2]).T); yaw = np.degrees(np.unwrap(np.arctan2(2*(q[:,0]*q[:,1]+q[:,2]*q[:,3]),1-2*(q[:,1]**2+q[:,2]**2)))); e = z + yaw / 120; on = (r < 4) & (z > 1.5) & (z < 45); s = np.where(on[50:] & on[:-50], e[50:] - e[:-50], 0); k = 0
        while k < len(s):
            if s[k] >= 2: m = k + int(np.argmax(s[k:k + 50])); c = m // 10; ev.append(f"nut{i} t={m*.004:.2f}: tilt " + " ".join("%.0f" % v for v in tilt[c - 6:c + 5]) + " | moved " + " ".join("%.1f" % v for v in mv[c - 6:c + 5])); k = m + 50
            else: k += 1
    print(d.split("/")[-1], " ".join(f"{x}: {np.any(v, axis=0).mean():.3f}" for x, v in S.items())); [print("   ", e) for e in ev]
