"""lever.py OUT.json [--csv OUT.csv] RUN [RUN ...]: what the faucet lever does and which torques act on it, from state logs.
J = joint inertia (armature + the lever's own), hand torque = sum over the hand's contacts of (p - axis point) x F . axis."""
import sys, json, csv
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
a = sys.argv[1:]; out = a.pop(0); cs = None
if a[0] == "--csv": cs = a[1]; a = a[2:]
res, rows = {}, []
for run in a:
    g = rlr_log.Log(run); n = g.names; m = g.model(); pre = n["key_bodies"][0][:-6]
    ih, it = (n["qpos"].index(pre + s) for s in ("handle_joint", "handle_temp_joint"))
    j = m.joint(pre + "handle_joint"); d, jid = j.dofadr[0], j.id; dT = m.joint(pre + "handle_temp_joint").dofadr[0]
    q, T, t = g.qpos[:, ih], g.qpos[:, it], g.time; v, vT = g.qvel[:, d], g.qvel[:, dT]
    dt = float(t[2] - t[1]); hb = n["body"].index(pre + "handle"); body = np.array(g.meta["geom_body"])
    N = len(q); off = g.contact_offset; step = np.repeat(np.arange(N), np.diff(off))[: len(g.contact_geom1)]
    b1, b2 = body[g.contact_geom1], body[g.contact_geom2]; on = (b1 == hb) | (b2 == hb)
    # joint axis and anchor from the logged body pose; handle_temp_joint comes first, so its axis is fixed and handle_joint turns with it
    import mujoco
    data = mujoco.MjData(m); axis = np.zeros((N, 3)); anc = np.zeros((N, 3)); idx = np.unique(step[on])
    kb = n["key_bodies"].index(pre + "handle")
    tq = np.zeros(N); Fn = np.zeros(N); arm = np.full(N, np.nan); tw = np.zeros(N)
    for i in idx:
        quat = g.body_xquat[i, kb]; mat = np.zeros(9); mujoco.mju_quat2Mat(mat, quat); mat = mat.reshape(3, 3)
        ax = mat @ m.jnt_axis[jid]; an = g.body_xpos[i, kb] + mat @ m.jnt_pos[jid]
        for c in range(off[i], off[i + 1]):
            if not on[c]: continue
            fr = np.asarray(g.contact_frame[c]).reshape(3, 3); f = fr.T @ g.contact_force[c][:3]; mo = fr.T @ g.contact_force[c][3:6]
            if b1[c] == hb: f, mo = -f, -mo                     # contact force acts on geom2, minus it on geom1
            r = g.contact_pos[c] - an; x = float((np.cross(r, f) + mo) @ ax); tq[i] += x
            Fn[i] += g.contact_force[c][0]; w = g.contact_force[c][0]; tw[i] += w
            arm[i] = (0 if np.isnan(arm[i]) else arm[i]) + w * np.linalg.norm(r - (r @ ax) * ax)
    arm = np.where(tw > 0, arm / np.where(tw > 0, tw, 1), np.nan)
    A, L, D = float(m.dof_armature[d]), float(m.dof_frictionloss[d]), float(m.dof_damping[d]); own = float(m.dof_M0[d]) - A
    acc = np.gradient(v, dt); J = own + A
    dv = np.append(np.diff(v) / dt, 0)
    fr = np.zeros(N)                                       # dry friction the solver applied
    eo = g.efc_offset; es = np.repeat(np.arange(N), np.diff(eo))[: len(g.efc_type)]
    fl = (g.efc_type == 1) & (g.efc_id == d); fr[es[fl]] = g.efc_force[fl]
    k1 = int((q > .01).argmax()) if (q > .01).any() else None; k4 = int((q > .40).argmax()) if (q > .40).any() else None
    touch = int(idx[0]) if len(idx) else None
    en = N - 1 if k4 is None else k4
    e = slice(k1 or 0, en); 
    r = {"armature": A, "frictionloss": L, "damping": D, "own_inertia": own, "lever_mass_kg": float(m.body_mass[hb]), "dt": dt, "t_end": float(t[-1]),
         "t_touch": touch and float(t[touch]), "t_0.01": k1 and float(t[k1]), "t_0.40": k4 and float(t[k4]),
         "open_time_s": (k4 - k1) * dt if k4 and k1 else None, "angle_max": float(q.max()), "angle_end": float(q[-1]), "temp_min": float(T.min()), "temp_max": float(T.max()), "temp_end": float(T[-1]),
         "speed_max": float(v.max()), "kinetic_J_max": float((.5 * J * v ** 2).max()),
         "work_hand_J": float((tq * v)[e].sum() * dt), "work_friction_J": float((-fr * v)[e].sum() * dt), "work_damping_J": float((D * v * v)[e].sum() * dt),
         "kinetic_end_J": float(.5 * J * v[en] ** 2), "hand_torque_max": float(tq[e].max()), "hand_torque_mean": float(tq[e].mean()), "inertial_torque_max": float((J * dv)[e].max()), "inertial_torque_mean": float((J * dv)[e].mean()), "damping_torque_max": float((D * v)[e].max()), "friction_torque_mean": float(-fr[e].mean()),
         "contact_radius_m_median": float(np.nanmedian(arm[e])), "normal_force_max": float(Fn[e].max()), "normal_force_median_in_contact": float(np.median(Fn[e][Fn[e] > 0])) if (Fn[e] > 0).any() else None,
         "balance_residual_rms_Nm": float(np.sqrt(np.mean((tq + fr - D * v - J * dv)[e] ** 2)))}
    res[run] = r; print(run, json.dumps(r, indent=0).replace("\n", " "))
    lab = run.rstrip("/").split("/")[-1]
    for i in range(0, N, 10): rows.append([lab, *(f"{x:.5g}" for x in (t[i], q[i], v[i], T[i], tq[i], -fr[i], D * v[i], J * dv[i], Fn[i]))])
json.dump(res, open(out, "w"), indent=1)
if cs:
    w = csv.writer(open(cs, "w")); w.writerow("run t_s angle_rad speed_rad_s temp_rad hand_torque_Nm friction_torque_Nm damping_torque_Nm inertial_torque_Nm normal_force_N".split()); w.writerows(rows)
