"""Review fixes for ketchup_swap-R01: OSC coupling with uncouple_pos_ori, and when the torque limits are hit.
Usage: $PY coupling.py AS_IS_RUN CORRECTED_RUN OUT.json
1. On the as-is states (t > 0.3 s, every 10th step), for the as-is and the corrected model:
   Lp = (Jp M^-1 Jp^T)^-1, Lo = (Jo M^-1 Jo^T)^-1, L = (J M^-1 J^T)^-1, P = I - M^-1 J^T L J (osc.py, control_utils.py);
   Cpo = Jp M^-1 Jo^T Lo [m], Cop = Jo M^-1 Jp^T Lp [1/m]: the off-diagonal blocks of J M^-1 J^T blockdiag(Lp, Lo);
   and max |J M^-1 P^T| (the nullspace term's effect on the task acceleration; 0 up to rounding).
2. Torque-limit intervals of joints 2 and 6 in both runs; first replay step; gripper height around 4.95 s."""
import json, sys
import numpy as np
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL
import mujoco

A, B, OUT = sys.argv[1:4]
la, lb = RL.Log(A), RL.Log(B)
R = {}

def blocks(m, d, q):
    d.qpos[:] = q; mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, M, d.qM); M = M[:7, :7]
    sid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "gripper0_right_grip_site")
    jp = np.zeros((3, m.nv)); jr = np.zeros((3, m.nv)); mujoco.mj_jacSite(m, d, jp, jr, sid)
    Jp, Jo = jp[:, :7], jr[:, :7]; J = np.vstack([Jp, Jo]); Mi = np.linalg.inv(M)
    Lp = np.linalg.pinv(Jp @ Mi @ Jp.T); Lo = np.linalg.pinv(Jo @ Mi @ Jo.T); L = np.linalg.pinv(J @ Mi @ J.T)
    P = np.eye(7) - Mi @ J.T @ L @ J
    return Jp @ Mi @ Jo.T @ Lo, Jo @ Mi @ Jp.T @ Lp, np.abs(J @ Mi @ P.T).max()

rows = np.where(la.time > 0.3)[0][::10]
C = {}
for nm, lg in (("asis", la), ("corr", lb)):
    m = lg.model(); d = mujoco.MjData(m)
    out = [blocks(m, d, la.qpos[i]) for i in rows]
    C[nm] = out
    R["Cpo_max_abs_m_" + nm] = round(float(max(np.abs(o[0]).max() for o in out)), 3)
    R["Cop_max_abs_per_m_" + nm] = round(float(max(np.abs(o[1]).max() for o in out)), 3)
    R["Cpo_median_max_abs_m_" + nm] = round(float(np.median([np.abs(o[0]).max() for o in out])), 3)
    R["Cop_median_max_abs_per_m_" + nm] = round(float(np.median([np.abs(o[1]).max() for o in out])), 3)
    R["nullspace_task_effect_max_" + nm] = float("%.2e" % max(o[2] for o in out))
R["Cpo_max_abs_diff_models_m"] = round(float(max(np.abs(a[0] - b[0]).max() for a, b in zip(C["asis"], C["corr"]))), 3)
R["Cop_max_abs_diff_models_per_m"] = round(float(max(np.abs(a[1] - b[1]).max() for a, b in zip(C["asis"], C["corr"]))), 3)
R["coupling_states"] = len(rows)

def intervals(lg, j, lim):
    c = np.abs(np.nan_to_num(lg.ctrl[:, j])) >= lim - 1e-6
    idx = np.where(c)[0]; out = []
    if len(idx):
        s = idx[0]; p = idx[0]
        for i in list(idx[1:]) + [None]:
            if i is None or i != p + 1:
                out.append([round(float(lg.time[s]), 3), round(float(lg.time[p]), 3), int(p - s + 1)]); s = i
            p = i if i is not None else p
    return out

lim = la.model().actuator_ctrlrange[:7, 1]
for nm, lg in (("asis", la), ("corr", lb)):
    for j in (1, 5):
        R["limit_intervals_j%d_%s [t0,t1,steps]" % (j + 1, nm)] = intervals(lg, j, lim[j])
R["first_replay_t"] = round(float(la.time[np.where(la.phase == 1)[0][0]]), 3)
gi = la.names["key_bodies"].index("gripper0_right_right_gripper")
z = la.body_xpos[:, gi, 2]
w = (la.time > 3.8) & (la.time < 8.6)
R["gripper_z_max_3.8_8.6s_asis"] = {"t": round(float(la.time[w][np.argmax(z[w])]), 3), "z_m": round(float(z[w].max()), 3)}
R["gripper_z_asis"] = {str(t): round(float(z[np.searchsorted(la.time, t)]), 3) for t in (3.8, 4.5, 4.9, 4.95, 5.0, 5.5, 6.5, 8.0)}
json.dump(R, open(OUT, "w"), indent=1)
print(json.dumps(R))
