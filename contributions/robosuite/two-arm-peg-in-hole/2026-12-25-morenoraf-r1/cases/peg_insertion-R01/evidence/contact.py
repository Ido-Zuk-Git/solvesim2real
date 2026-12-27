"""contact.py OUTDIR RUNDIR [RUNDIR ...] (run with $PY): net force of the plate on the peg, split into normal and tangential parts, from the
logs.  Steps in which the engine reports a contact normal pointing into the plate (cylinder-box quirk) are counted and left out of
the ratios.  Writes OUTDIR/contact.csv (one row per run) and OUTDIR/series_<run>.csv (every 20 ms)."""
import csv, json, sys
from pathlib import Path
import numpy as np
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); rows = []
for d in sys.argv[2:]:
    f = next(Path(d, "log").glob("seed_*.npz")); z = np.load(f); n = json.loads(f.with_suffix(".json").read_text())["names"]
    pg, hg = n["geom"].index("peg_g0"), [n["geom"].index(f"hole_g{i}") for i in range(4)]
    T, off = len(z["time"]), z["contact_offset"]
    hit = ((z["contact_geom1"] == pg) & np.isin(z["contact_geom2"], hg)) | ((z["contact_geom2"] == pg) & np.isin(z["contact_geom1"], hg))
    slot = np.repeat(np.arange(T), np.diff(off)); F = np.zeros((T, 3))
    s = np.where(z["contact_geom2"] == pg, 1, -1)
    np.add.at(F, slot[hit], (np.einsum("nji,nj->ni", z["contact_frame"].reshape(-1, 3, 3), z["contact_force"][:, :3]) * s[:, None])[hit])
    def R(b):
        w, x, y, q = z["body_xquat"][:, n["key_bodies"].index(b)].T
        return np.stack([np.stack([1-2*(y*y+q*q), 2*(x*y-w*q), 2*(x*q+w*y)], 1), np.stack([2*(x*y+w*q), 1-2*(x*x+q*q), 2*(y*q-w*x)], 1),
                         np.stack([2*(x*q-w*y), 2*(y*q+w*x), 1-2*(x*x+y*y)], 1)], 1)
    Rh = R("hole_main"); N = z["contact_frame"].reshape(-1, 3, 3)[:, 0] * s[:, None]
    c = np.einsum("ni,ni->n", N, Rh[slot][:, :, 2]); rev = np.zeros(T, bool); rev[slot[hit & (c < 0)]] = True
    good = hit & (c > 0); tn = np.degrees(np.arccos(np.clip(c, -1, 1)))
    L = np.einsum("nji,nj->ni", Rh, F)            # force on the peg in plate axes
    fn, ft = L[:, 2], np.hypot(L[:, 0], L[:, 1]); t, tip = z["time"], z["tip_in_hole"] * 1e3
    lat = np.hypot(tip[:, 0], tip[:, 1]); ph = z["phase"]; mu = z["contact_friction"][hit, 0]
    toward = -(L[:, 0] * tip[:, 0] + L[:, 1] * tip[:, 1]) / np.maximum(lat, 1e-9)      # + = towards the hole centre
    tilt = np.degrees(np.arccos(np.clip(Rh[:, 2, 2], -1, 1)))
    ang = np.degrees(np.arccos(np.clip(np.abs(np.einsum("ni,ni->n", R("peg_main")[:, :, 2], Rh[:, :, 2])), -1, 1)))
    last = (t > 10) & (fn > 1) & ~rev; sl = (ph == 2) & (fn > 1) & ~rev; r = ft / np.maximum(fn, 1e-9)
    name = Path(d).name; g = lambda v, k: round(float(np.median(v[k])), 3) if k.any() else ""
    j5, j15 = np.searchsorted(t, 10.0), T - 2
    rows.append(dict(run=name, mu=round(float(mu.max()), 3) if len(mu) else "", final_phase=n["phase"][ph[-1]], t_slide=round(float(t[np.argmax(ph == 2)]), 3),
        t_drop=round(float(t[np.argmax(ph == 3)]), 3) if (ph == 3).any() else "", lat_touch_mm=round(lat[np.argmax(ph == 2)], 2), lat_10s_mm=round(lat[j5], 2),
        lat_end_mm=round(lat[-1], 2), depth_end_mm=round(tip[-1, 2], 2), ratio_after10s_med=g(r, last), ratio_after10s_med_reversed_kept=g(r, (t > 10) & (fn > 1)), ratio_after10s_min=round(float(r[last].min()), 3) if last.any() else "",
        Fn_after10s_med=g(fn, last), Ft_after10s_med=g(ft, last), Ft_toward_hole_med=g(toward, last), ratio_slide_med=g(r, sl), ratio_slide_max=round(float(r[sl].max()), 3) if sl.any() else "",
        peg_plate_angle_10s=round(ang[j5], 2), plate_tilt_10s=round(tilt[j5], 2), reversed_steps=int((rev & (ph == 2)).sum()), slide_steps=int((ph == 2).sum()), reversed_share_of_normal_force=round(float(z["contact_force"][hit & (c < 0) & (ph[slot] == 2), 0].sum() / z["contact_force"][hit & (ph[slot] == 2), 0].sum()), 4), normal_tilt_deg_med=round(float(np.median(tn[good & (ph[slot] == 2)])), 2),
        force_10s_plate_axes_N=" ".join(f"{x:.2f}" for x in L[j5]), ratio_10s=round(float(r[j5]), 3) if fn[j5] > 1 else "",
        ratio_10s_on_peg_end_face=round(float(np.sqrt(max((F[j5] ** 2).sum() - (F[j5] @ R("peg_main")[j5, :, 2]) ** 2, 0)) / abs(F[j5] @ R("peg_main")[j5, :, 2])), 3) if fn[j5] > 1 else "",
        loaded_frac_after10s=round(float((fn[t > 10] > 1).mean()), 3)))
    with open(out / f"series_{name}.csv", "w") as h:
        w = csv.writer(h); w.writerow(["t_s", "lateral_mm", "depth_mm", "Fn_N", "Ft_N", "phase", "reversed"])
        w.writerows([[f"{t[i]:.3f}", f"{lat[i]:.3f}", f"{tip[i,2]:.3f}", f"{fn[i]:.3f}", f"{ft[i]:.3f}", n["phase"][ph[i]], int(rev[i])] for i in range(0, T - 1, 10)])
with open(out / "contact.csv", "w") as h:
    w = csv.DictWriter(h, rows[0]); w.writeheader(); w.writerows(rows)
print(open(out / 'contact.csv').read())
