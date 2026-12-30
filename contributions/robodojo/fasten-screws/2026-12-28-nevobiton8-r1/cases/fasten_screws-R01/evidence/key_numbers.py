"""The key moment's numbers as the page and its figures print them.  usage: key_numbers.py AS_IS CORRECTED OUT.json   (nut 0 of layout 8, free from 6.968 s; "at 7.60 s" = the picture)"""
import json, sys, numpy as np
o = {}
for name, d in zip("ac", sys.argv[1:3]):
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; P = Z["nut0_pose"]; b = np.array(D["bolts_xy_top_m"]["bolt0"]); q = P[:, 3:]; F = Z["nut_contact"][:, 0]
    z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))); tilt = np.degrees(np.arccos(np.clip(1 - 2 * (q[:, 0]**2 + q[:, 1]**2), -1, 1))); f = F[:, 2:6, 3].sum(1)
    r = np.flatnonzero((f > 0) & (t > 6.6) & (t < 7.4))[-1] + 1; later = np.flatnonzero(f[r:] > 0); e = r + (later[0] if len(later) else len(f) - r) - 1; k = int(np.argmin(abs(t - 7.6)))
    m = lambda x, n: f"{x:.{n}f}".replace("-", "−"); s = lambda x, n: ("+" if round(x, n) >= 0 else "") + m(x, n)
    o[name] = dict(t_release=m(t[r - 1], 3), t_free_end=m(t[e], 3), h0=m(z[r], 2), h1=m(z[e], 2), h76=m(z[k], 2), tilt76=m(tilt[k], 1), off76=m(1000 * np.hypot(*(P[k, :2] - b[:2])), 2), dh=m(z[e] - z[r], 2), th=s(yaw[r] - yaw[e], 1), slip=m(z[e] - z[r] + (yaw[e] - yaw[r]) / 120, 2),
        Npeak=m(F[r:e, 1, 3].max(), 0), Nrest=m(np.median(F[e - 50:e, 1, 3]), 1), Fzrest=m(F[e - 50:e, 1, 2].mean(), 2), points=m(np.median(F[r:e, 1, 4]), 0))
o.update({k: o["c"][k] for k in ("Nrest", "th")}); json.dump(o, open(sys.argv[3], "w"), indent=1, ensure_ascii=False); print(json.dumps(o, indent=1, ensure_ascii=False))
