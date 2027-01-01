"""insertion.py RUN_ASIS RUN_CORRECTED OUT.csv T0 T1: per 50 ms: rod tip relative to the rim (stand frame, mm), tilt, angle of the
frame in the hand, deepest rod-in-stand contact (mm), its force (N), sum of normal forces and grip force."""
import sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log, mujoco
TIP = np.array([0.04375, 0, -0.13445]); RIM = np.array([0, .045, .08])
def R(q):
    M = np.zeros(9); mujoco.mju_quat2Mat(M, q); return M.reshape(3, 3)
out = open(sys.argv[3], "w"); out.write("run,time_s,phase,tip_x_mm,tip_y_mm,tip_z_mm,tilt_deg,turn_in_hand_deg,depth_mm,sumN_N,maxN_N,grip_N\n")
t0, t1 = float(sys.argv[4]), float(sys.argv[5])
for name, D in (("as_is", sys.argv[1]), ("corrected", sys.argv[2])):
    L = rlr_log.Log(D); n = L.names["geom"]; rel0 = None
    for j in range(0, len(L.time), 25):
        t = float(L.time[j])
        if t < t0 or t > t1: continue
        p, q = L.body_xpos[j], L.body_xquat[j]; Rs, Rf, Rh = R(q[0]), R(q[1]), R(q[7]); tip = 1e3 * (Rs.T @ (p[1] + Rf @ TIP - p[0]) - RIM)
        rel = Rh.T @ Rf; rel0 = rel if rel0 is None else rel0
        turn = np.degrees(np.arccos(np.clip((np.trace(rel0.T @ rel) - 1) / 2, -1, 1))); dep = tot = mx = grip = 0.0
        s = L.contact_slice(j)
        for a, b, f, d in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_dist[s]):
            x = n[a] + " " + n[b]
            if "frame_" in x and "stand_wall" in x and f[0] > 0: dep = max(dep, -1e3 * float(d)); tot += float(f[0]); mx = max(mx, float(f[0]))
            if "frame_" in x and "gripper" in x: grip += float(f[0])
        out.write(f"{name},{t:.2f},{L.phase[j]},{tip[0]:.2f},{tip[1]:.2f},{tip[2]:.2f},{np.degrees(np.arccos(min(1, Rs[:, 2] @ Rf[:, 2]))):.2f},{turn:.1f},{dep:.3f},{tot:.1f},{mx:.1f},{grip:.1f}\n")
