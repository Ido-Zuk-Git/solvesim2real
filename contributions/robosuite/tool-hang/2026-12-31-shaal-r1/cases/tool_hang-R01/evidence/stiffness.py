"""stiffness.py RUNDIR...: body masses, and force over depth per rod-wall contact point, measured against k = m/((1-d) T^2)."""
import sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
for D in sys.argv[1:]:
    L = rlr_log.Log(D); m = L.model(); n = L.names["geom"]
    M = {b: float(m.body(b + "_root").subtreemass[0]) for b in ("stand", "frame", "tool")}
    a, b = np.array(L.contact_geom1), np.array(L.contact_geom2)
    w = np.array([x.startswith("stand_wall") for x in n]); v = np.array([x == "frame_vertical_frame" for x in n])
    F = np.array(L.contact_force)[:, 0]; d = -np.array(L.contact_dist); vel = np.abs(np.array(L.contact_relvel)[:, 0])
    k = ((w[a] & v[b]) | (w[b] & v[a])) & (F > 1) & (d > 1e-6) & (vel < 1e-3)
    if not k.any(): print(D.split("/")[-1], "no steady rod-wall contact"); continue
    T = float(np.median(np.array(L.contact_solref)[k, 0])); imp = float(np.median(np.array(L.contact_solimp)[k, 0]))
    mu = M["frame"] * M["stand"] / (M["frame"] + M["stand"])
    print(D.split("/")[-1], {x: round(y, 4) for x, y in M.items()}, "T %.4f d %.4f" % (T, imp),
          "predicted %.1f N/mm" % (1e-3 * mu / ((1 - imp) * T * T)),
          "measured median %.1f (quartiles %.1f, %.1f) N/mm, n %d" % (*[1e-3 * np.percentile(F[k] / d[k], p) for p in (50, 25, 75)], k.sum()),
          "contact dim/friction", np.array(L.contact_friction)[k][0][:1])
