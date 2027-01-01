"""measure.py RUN_DIR OUT.csv [T0 T1]: press, drag, speed and the controller's pull of one logged run (run with $PY).

Per physics step while the pad wipes: press N = sum of the normal forces table -> pad, drag = length of the sum of the
friction forces, speed = horizontal speed of the pad.  Per 0.1 s also what the arm controller asks for: the force
Lambda (kp e - kd v) of robosuite/controllers/parts/arm/osc.py, rebuilt from the logged joint state and goal
(kp 150, kd 2 sqrt(150), Lambda = (J M^-1 J^T)^-1), its horizontal part (pull) and its downward part.
Medians are over the wiping phase between T0 and T1 (default: all of it).
"""
import json
import sys

sys.path.insert(0, "sim/tools/lib")
import mujoco
import numpy as np
import rlr_log

L = rlr_log.Log(sys.argv[1])
t0, t1 = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0.0, 1e9)
T = L.T
table = L.names["geom"].index("table_collision")
on = (L.contact_geom1 == table) | (L.contact_geom2 == table)
sign = np.where(L.contact_geom1[on] == table, 1.0, -1.0)  # force on geom2 in contact_frame -> force on the pad
fr = L.contact_frame[on].reshape(-1, 3, 3)
fw = np.einsum("nij,ni->nj", fr, L.contact_force[on, :3]) * sign[:, None]  # world axes
F = np.column_stack([np.bincount(L.contact_slot[on], fw[:, k], T) for k in range(3)])
press, drag = F[:, 2], np.hypot(F[:, 0], F[:, 1])
mu_set = np.unique(L.contact_friction[on][:, 0])
b = L.names["key_bodies"].index("gripper0_right_wiping_gripper")
pos, vel = L.body_xpos[:, b], L.body_vel_lin[:, b]
speed = np.hypot(vel[:, 0], vel[:, 1])
left = L.mark_visible.sum(1)

m = L.model()
m = m[0] if isinstance(m, tuple) else m
d = mujoco.MjData(m)
site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "gripper0_right_grip_site")
base = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "robot0_right_center")
kp, kd = 150.0, 2 * np.sqrt(150.0)
M = np.zeros((m.nv, m.nv))
rows = []
for j in range(0, T - 1, 50):
    if L.phase[j] != 1 or not t0 <= L.time[j] <= t1:
        continue
    d.qpos[:], d.qvel[:] = L.qpos[j], L.qvel[j]
    mujoco.mj_forward(m, d)
    mujoco.mj_fullM(m, M, d.qM)
    J = np.zeros((3, m.nv))
    mujoco.mj_jacSite(m, d, J, None, site)
    Lam = np.linalg.inv(J @ np.linalg.solve(M, J.T))
    goal = d.site_xpos[base] + d.site_xmat[base].reshape(3, 3) @ L.controller_goal_pos[j]
    f_goal, f_all = Lam @ (kp * (goal - d.site_xpos[site])), Lam @ (kp * (goal - d.site_xpos[site]) - kd * (J @ d.qvel))
    rows.append([L.time[j], press[j], drag[j], 1e3 * speed[j], left[j], np.hypot(*f_goal[:2]), -f_goal[2],
                 np.hypot(*f_all[:2]), 1e3 * np.hypot(*(goal - d.site_xpos[site])[:2]), Lam[0, 0], Lam[1, 1], Lam[2, 2]])
R = np.array(rows)
head = "time_s,press_N,drag_N,speed_mm_s,marks_left,pull_N,push_down_N,pull_with_damping_N,goal_ahead_mm,Lxx_kg,Lyy_kg,Lzz_kg"
np.savetxt(sys.argv[2], R, "%.4g", ",", header=head, comments="")
w = (L.phase == 1) & (L.time >= t0) & (L.time <= t1) & (press > 0.5)
wj = np.flatnonzero(w)
path = float(np.hypot(*(np.diff(pos[:, :2], axis=0)[w[1:]]).T).sum())
out = {
    "run": sys.argv[1], "window_s": [round(float(L.time[wj[0]]), 2), round(float(L.time[wj[-1]]), 2)],
    "contact_friction_set": [round(float(x), 4) for x in mu_set],
    "press_N_median": round(float(np.median(press[w])), 2), "press_N_max": round(float(press[w].max()), 1),
    "drag_N_median": round(float(np.median(drag[w])), 2),
    "drag_over_press_median": round(float(np.median(drag[w] / press[w])), 3),
    "speed_mm_s_median": round(float(1e3 * np.median(speed[w])), 2), "path_mm": round(1e3 * path, 1),
    "marks_left_at_end": int(left[-1]),
    "pull_N_median": round(float(np.median(R[:, 5])), 2), "push_down_N_median": round(float(np.median(R[:, 6])), 2),
    "Lambda_xx_yy_zz_kg_median": [round(float(x), 2) for x in np.median(R[:, 9:12], 0)],
}
print(json.dumps(out, indent=1))
