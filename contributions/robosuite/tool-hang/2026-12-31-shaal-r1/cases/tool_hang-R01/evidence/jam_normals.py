"""jam_normals.py RUNDIR...: while the frame is held and the rod tip is in or on the hole but stands still, which rod part bears on
the stand and how steep the contact normal is against the rod axis (0 deg: a step or end face, 90 deg: the smooth side)."""
import sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log, mujoco
TIP = np.array([0.04375, 0, -0.13445]); RIM = np.array([0, .045, .08])
def mat(q):
    M = np.zeros(9); mujoco.mju_quat2Mat(M, q); return M.reshape(3, 3)
for D in sys.argv[1:]:
    L = rlr_log.Log(D); n = L.names["geom"]; ph = np.array(L.phase); J = np.flatnonzero(ph == 1)[::25]; h = L.time[1] - L.time[0]
    P = np.array([mat(L.body_xquat[j][0]).T @ (L.body_xpos[j][1] + mat(L.body_xquat[j][1]) @ TIP - L.body_xpos[j][0]) - RIM for j in J]) * 1e3
    still = np.r_[False, np.linalg.norm(np.diff(P, axis=0), axis=1) < 0.05] & (np.abs(P[:, :2]).max(1) < 10) & (P[:, 2] < 1) & (P[:, 2] > -130)
    S = {}; f_axial = {}
    for j in J[still]:
        s = L.contact_slice(j); ax = mat(L.body_xquat[j][1])[:, 2]
        for a, b, f, fr in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_frame[s]):
            A, B = n[a], n[b]
            if f[0] < 1 or not ("stand_wall" in A + B and "frame_" in A + B): continue
            part = (A if A.startswith("frame") else B).replace("frame_", ""); part = "cone" if "cone" in part else part
            ang = np.degrees(np.arccos(min(1, abs(np.array(fr).reshape(3, 3)[0] @ ax))))
            key = part + (" step<30" if ang < 30 else " oblique" if ang < 60 else " side>60"); S[key] = S.get(key, 0) + f[0] * 25 * h
    print(D.split("/")[-1], "still %.1f s" % (still.sum() * 25 * h), "tip at", [round(float(v), 1) for v in P[still].mean(0)] if still.any() else None,
          "impulse N s by part and normal:", {k: round(float(v), 1) for k, v in sorted(S.items(), key=lambda x: -x[1])})
