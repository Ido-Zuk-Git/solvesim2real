"""fingers.py RUN_DIR [RUN_DIR ...] --out FILE.json : finger travel, finger loads and plate progress in the push phase.
q1, q2: opening of finger 1, 2 (mm, 0 = closed, 40 = fully open).  F1, F2: force of all contacts on the finger (body and pad),
component along the finger's closing direction (N, positive = pushes the finger shut)."""
import argparse, json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--series", action="store_true")
a = ap.parse_args(); res = {}
for d in a.runs:
    L = rlr_log.Log(d); t = np.asarray(L.time); ph = np.asarray(L.phase); q = np.asarray(L.qpos[:, 7:9]) * 1e3 * [1, -1]
    af = np.asarray(L.actuator_force[:, 7:9]) * [1, -1]
    off = np.asarray(L.contact_offset); g1, g2 = np.asarray(L.contact_geom1), np.asarray(L.contact_geom2)
    f, fr = np.asarray(L.contact_force)[:, :3], np.asarray(L.contact_frame).reshape(-1, 3, 3)
    row = np.repeat(np.arange(len(off) - 1), np.diff(off)); fw = np.einsum("ni,nij->nj", f, fr)      # on geom2, world
    names = L.names["geom"]; bi = L.names["key_bodies"].index("gripper0_right_leftfinger")
    quat = np.asarray(L.body_xquat[:, bi]); w, x, y, z = quat.T
    ax = np.stack([2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)], 1)          # finger slide axis (+ opens finger 1)
    F = np.zeros((len(t), 2)); Fp = np.zeros((len(t), 2))
    for k, s in ((1, 1), (2, -1)):
        ids = [i for i, n in enumerate(names) if n and f"finger{k}_" in n and "collision" in n]
        for g, sg in ((g2, 1), (g1, -1)):
            m = np.isin(g, ids); v = -s * sg * np.einsum("ni,ni->n", fw[m], ax[row[m]]); np.add.at(F[:, k - 1], row[m], v)
            o = (g1 if sg == 1 else g2)[m]; pl = np.array([(names[i] or "").startswith("plate") for i in o], bool)
            np.add.at(Fp[:, k - 1], row[m][pl], v[pl])
    p = (ph == 3); p[-1] = False
    ki = L.names["key_bodies"]; plate = np.asarray(L.body_xpos[:, ki.index("plate_1_main" if "plate_1_main" in ki else "yellow_plate_1_main")]); ee = np.asarray(L.body_xpos[:, ki.index("gripper0_right_eef")])
    dq = np.abs(q[p, 0] - q[p, 1]); mm = lambda v: [round(float(u), 2) for u in (np.min(v), np.median(v), np.max(v))]
    r = {"push_time_s": [round(float(t[p][0]), 3), round(float(t[p][-1]), 3)], "q1_mm_min_med_max": mm(q[p, 0]), "q2_mm_min_med_max": mm(q[p, 1]),
         "abs_diff_mm_min_med_max": mm(dq), "share_of_push_diff_over_5mm": round(float(np.mean(dq > 5)), 3),
         "F1_N_min_med_max": mm(F[p, 0]), "F2_N_min_med_max": mm(F[p, 1]), "F1_plate_med": round(float(np.median(Fp[p, 0])), 2), "F2_plate_med": round(float(np.median(Fp[p, 1])), 2),
         "motor1_N_med": round(float(np.median(af[p, 0])), 2), "motor2_N_med": round(float(np.median(af[p, 1])), 2), "share_motor1_at_limit": round(float(np.mean(af[p, 0] > 19.99)), 3),
         "share_motor2_at_limit": round(float(np.mean(af[p, 1] > 19.99)), 3), "plate_path_mm": round(float(np.linalg.norm(np.diff(plate[::25, :2], axis=0), axis=1).sum() * 1e3), 1),
         "plate_end_xy_m": [round(float(v), 4) for v in plate[-1, :2]]}
    i = np.where(p)[0]; s = i[::50]
    if a.series:
        r["series"] = {"t": t[s].round(3).tolist(), "phase_all_t": t[::50].round(3).tolist(), "q1": q[::50, 0].round(2).tolist(), "q2": q[::50, 1].round(2).tolist(), "phase": ph[::50].tolist(),
                       "F1": F[::50, 0].round(2).tolist(), "F2": F[::50, 1].round(2).tolist(), "m1": af[::50, 0].round(2).tolist(), "m2": af[::50, 1].round(2).tolist(),
                       "plate": plate[::50, :2].round(4).tolist(), "ee": ee[::50, :2].round(4).tolist()}
    res[d] = r; print(d, json.dumps({k: v for k, v in r.items() if k != "series"}))
json.dump(res, open(a.out, "w"))
