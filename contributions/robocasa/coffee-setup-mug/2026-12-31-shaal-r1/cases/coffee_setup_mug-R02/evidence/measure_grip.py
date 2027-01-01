"""measure_grip.py OUT.json LABEL=RUN_DIR [LABEL=RUN_DIR ...]: how hard the hand squeezes, from the logs.
Per run: mug mass; closing speed of a finger in free motion; and while the mug is held in the air (0.7 s after the close command
until the release, no contact of the mug with anything but the hand): finger opening q, the force of each finger's motor, the
normal force of the contacts on each side, the force the motor law min(kp*q, limit) predicts, lever arm, turn in the hand.
Writes OUT.json and the time series OUT.npz (columns: time, q1, motor1, N1, N2, turn_deg, tilt_deg, other contact N, lever m, q2)."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log


def rot(q):
    R = np.empty(9); mujoco.mju_quat2Mat(R, np.asarray(q, float)); return R.reshape(3, 3)


def angle(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


out, curves, res = sys.argv[1], {}, {}
for label, d in (a.split("=", 1) for a in sys.argv[2:]):
    L = rlr_log.Log(d); m = L.model(); r = json.load(open(d + "/run.json")); sm = r["scene_metrics"]
    kb = L.names["key_bodies"]; o = kb.index("obj_main"); h = kb.index("gripper0_right_right_gripper")
    b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); mass = float(m.body_mass[b])
    act = [a for a in range(m.nu) if "finger_joint" in m.actuator(a).name]; fj = [int(m.actuator_trnid[a, 0]) for a in act]
    qa = [int(m.jnt_qposadr[j]) for j in fj]; va = [int(m.jnt_dofadr[j]) for j in fj]
    kp = float(m.actuator_gainprm[act[0], 0]); lim = float(m.actuator_forcerange[act[0], 1]); damp = float(m.dof_damping[va[0]])
    mug = {g for g in range(m.ngeom) if m.geom_bodyid[g] == b}
    fin = {g: (1 if "finger1" in m.geom(g).name else 2) for g in range(m.ngeom) if "finger" in (m.geom(g).name or "") and "collision" in m.geom(g).name}
    motor = lambda i, k: float(np.clip(kp * (L.ctrl[i, act[k]] - L.qpos[i, qa[k]]), -lim, lim))
    tc, to = 0.5 + sm["t_close_s"], 0.5 + sm["t_open_s"]  # the log's clock starts at 0.5 s
    i0 = int(np.searchsorted(L.time, tc + 0.7)); R0 = rot(L.body_xquat[i0, h]).T @ rot(L.body_xquat[i0, o]); rows = []
    for i in range(int(np.searchsorted(L.time, tc - 0.3)), min(int(np.searchsorted(L.time, to + 1.5)), len(L.time) - 1), 10):
        s = L.contact_slice(i); N = [0.0, 0.0]; P = np.zeros(3); oth = 0.0
        for a, c, f, p in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s]):
            if (a in mug) == (c in mug): continue
            k = c if a in mug else a
            if k in fin: N[fin[k] - 1] += float(f[0]); P += f[0] * p
            else: oth += float(f[0])
        lev = float(np.linalg.norm((L.body_xipos[i, o] - P / sum(N))[:2])) if min(N) > 0.05 else np.nan
        Ro = rot(L.body_xquat[i, o]); turn = angle(R0.T @ rot(L.body_xquat[i, h]).T @ Ro)
        rows.append([L.time[i], L.qpos[i, qa[0]], motor(i, 0), N[0], N[1], turn, np.degrees(np.arccos(np.clip(Ro[2, 2], -1, 1))), oth, lev, -L.qpos[i, qa[1]]])
    A = np.array(rows, float); curves[label] = A
    H = A[(A[:, 0] > tc + 0.7) & (A[:, 0] < to) & (A[:, 3] > 0.05) & (A[:, 4] > 0.05) & (A[:, 7] < 0.01)]
    q3 = lambda x: [round(float(v), 4) for v in np.nanpercentile(x, [0, 50, 100])]
    w = (L.time > tc) & (L.time < tc + 0.7); res[label] = dict(
        seed=r["seed"], mug=sm["mug"], mass_kg=round(mass, 4), weight_N=round(mass * 9.81, 3), success=sm["success"], t_close_log_s=tc, t_open_log_s=to,
        kp_N_per_m=kp, limit_N=lim, joint_damping=damp, peak_closing_speed_finger1_mm_s=round(float(-L.qvel[w, va[0]].min()) * 1e3, 1),
        samples_held_in_air=len(H), held_min_median_max=None if not len(H) else dict(opening_q1_mm=q3(H[:, 1] * 1e3), opening_q2_mm=q3(H[:, 9] * 1e3), finger_gap_mm=q3((H[:, 1] + H[:, 9]) * 1e3 - 1), motor1_N=q3(np.abs(H[:, 2])),
            contact_N1=q3(H[:, 3]), contact_N2=q3(H[:, 4]), lever_mm=q3(H[:, 8] * 1e3), load_torque_Nm=q3(H[:, 8] * mass * 9.81)),
        turn_in_hand_deg_max=round(float(np.nanmax(A[(A[:, 0] >= tc + .7) & (A[:, 0] <= to), 5])), 1),
        turn_in_hand_deg_at_release=round(float(A[A[:, 0] <= to][-1, 5]), 1),
        final={k: round(sm[k], 1) for k in ("mug_place_xy_mm", "mug_tilt_deg", "mug_max_slip_in_hand_mm")})
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1)); np.savez(out.replace(".json", ".npz"), **curves)
