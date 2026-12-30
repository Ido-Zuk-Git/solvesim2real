"""The key moment in numbers: nut K around its release, as is and corrected: depth, tilt, turning, finger force, contact force on the bolt.
usage: drop.py AS_IS CORRECTED --nut K --t0 S --t1 S [--json OUT]"""
import argparse, json, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs=2); ap.add_argument("--nut", type=int, required=True); ap.add_argument("--t0", type=float, required=True)
ap.add_argument("--t1", type=float, required=True); ap.add_argument("--json"); a = ap.parse_args(); out = {}
for name, d in zip(("as is", "corrected"), a.runs):
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; P = Z[f"nut{a.nut}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{a.nut}"]); q = P[:, 3:]
    z = 8.6 - 1000 * (P[:, 2] - b[2]); r = 1000 * np.hypot(*(P[:, :2] - b[:2]).T); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0]**2 + q[:, 1]**2), -1, 1)))
    F = Z["nut_contact"][:, a.nut]; f = F[:, 2:6, 3].sum(1); N = F[:, 1, 3]; m = (t >= a.t0) & (t <= a.t1); last = np.flatnonzero(m & (f > 0) & (t < a.t0 + (a.t1 - a.t0) * .7)); rel = last[-1] + 1
    e = np.flatnonzero(m)[-1]; free = slice(rel, rel + int(np.argmax(f[rel:] > 0)) if (f[rel:] > 0).any() else len(f))
    print(f"{name}: last finger contact t = {t[rel-1]:.3f} s at depth {z[rel]:.2f} mm, off axis {r[rel]:.2f} mm, tilt {tilt[rel]:.1f} deg; the nut is free until t = {t[free.stop-1]:.3f} s, then at depth {z[free.stop-1]:.2f} mm, tilt {tilt[free.stop-1]:.1f} deg")
    print(f"   while free: down {z[free.stop-1]-z[rel]:.2f} mm, turned {yaw[rel]-yaw[free.stop-1]:+.1f} deg (+ = tightening; thread needs {120*(z[free.stop-1]-z[rel]):.0f} deg); normal forces on the bolt, sum: median {np.median(N[free]):.2f} N, largest {N[free].max():.0f} N at t = {t[free][np.argmax(N[free])]:.3f} s; last 0.2 s: vertical force of the bolt {F[free,1,2][-50:].mean():.2f} N")
    i = np.flatnonzero(m)[::2]; out[name] = {"t": t[i].round(3).tolist(), "depth": z[i].round(3).tolist(), "tilt": tilt[i].round(2).tolist(), "off": r[i].round(3).tolist(), "turn": (yaw[i[0]] - yaw[i]).round(2).tolist(), "finger": f[i].round(2).tolist(), "N": N[i].round(2).tolist(), "pose": P[i].round(6).tolist(), "bolt": b.tolist()}
if a.json: json.dump(out, open(a.json, "w"))
