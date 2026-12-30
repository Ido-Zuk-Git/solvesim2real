"""measure.py OUT.json RUN [RUN ...]: from the state log of each run: head angle, button travel, torque of the hand about the head's hinge,
gravity torque and torque of the lock's pin.  Positive torque opens the head."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
out = {}
for run in sys.argv[2:]:
    L = rlr_log.Log(run); m = L.model(); rj = json.load(open(run + "/run.json"))
    qn, bn = L.names["qpos"], L.names["body"]
    j = next(i for i in range(m.njnt) if m.joint(i).name.startswith("stand_mixer") and m.joint(i).name.endswith("_head_joint"))
    b = m.joint(m.joint(j).name.replace("_head_joint", "_button_head_lock_joint")).id
    qh, vh, qb = m.jnt_qposadr[j], m.jnt_dofadr[j], m.jnt_qposadr[b]; hb = m.jnt_bodyid[j]
    under = {hb} | {i for i in range(m.nbody) if m.body_parentid[i] == hb}
    d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]; mujoco.mj_kinematics(m, d); O, ax = d.xanchor[j].copy(), d.xaxis[j].copy()
    T = len(L.time); th = np.zeros(T); F = np.zeros((T, 3)); P = np.full((T, 3), np.nan); pin = np.zeros(T); bodies = {}
    for i in range(T - 1):
        s = L.contact_slice(i); w = 0
        for c in range(s.start, s.stop):
            g1, g2 = m.geom_bodyid[L.contact_geom1[c]], m.geom_bodyid[L.contact_geom2[c]]
            if (g1 in under) == (g2 in under): continue
            other = bn[g1 if g2 in under else g2]
            if "gripper" not in other and "robot" not in other: continue
            f = L.contact_frame[c].reshape(3, 3).T @ L.contact_force[c, :3] * (1 if g2 in under else -1)
            th[i] += np.cross(L.contact_pos[c] - O, f) @ ax; F[i] += f; n = np.linalg.norm(f); bodies[other] = bodies.get(other, 0) + n
            P[i] = L.contact_pos[c] * n + (0 if w == 0 else P[i]); w += n
        if w: P[i] /= w
        e = slice(L.efc_offset[i], L.efc_offset[i + 1]); eq = L.efc_type[e] == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)
        for k in np.flatnonzero(eq):
            if (m.equality(int(L.efc_id[e][k])).name or "").endswith("_head_lock"): pin[i] += L.efc_force[e][k]
    ang = np.degrees(L.qpos[:, qh]); I = [int(np.argmin(abs(L.time - t))) for t in np.arange(L.time[0], L.time[-1] + 1e-9, 0.05)]
    k = int(np.argmax(np.where(ang < 1, th, -1e9)))
    com = L.body_xipos[0, L.names["key_bodies"].index(bn[hb])]
    out[run.rstrip("/").split("/")[-1]] = dict(seed=rj["seed"], mixer=rj["scene_metrics"]["mixer"], success=rj["scene_metrics"]["success"], t_open_s=rj["scene_metrics"]["t_open_s"],
        episode_start_s=float(L.time[0]), head_max_deg=float(ang.max()), head_end_deg=float(ang[-1]), button_range_mm=(1e3 * m.jnt_range[b]).tolist(),
        button_max_mm=float(1e3 * L.qpos[:, qb].max()), button_min_mm=float(1e3 * L.qpos[:, qb].min()), gravity_torque_closed_Nm=float(L.qfrc_bias[0, vh]), hinge_friction_Nm=float(m.dof_frictionloss[vh]),
        hinge_damping=float(m.dof_damping[vh]), 
        head_mass_with_whisk_kg=float(m.body_subtreemass[hb]), hand_torque_max_Nm=float(th.max()), hand_force_at_that_time_N=float(np.linalg.norm(F[int(th.argmax())])),
        pin_torque_max_Nm=float(-pin.min()), head_first_above_1deg_s=float(L.time[np.argmax(ang > 1)]) if (ang > 1).any() else None,
        hand_torque_when_head_first_above_1deg_Nm=float(th[np.argmax(ang > 1)]) if (ang > 1).any() else None,
        largest_hand_torque_while_closed=dict(t=float(L.time[k]), torque_Nm=float(th[k]), force_N=F[k].tolist(), point=P[k].tolist(), pin_Nm=float(-pin[k]), head_deg=float(ang[k])),
        hinge=O.tolist(), hinge_axis=ax.tolist(), head_com=com.tolist(), contact_bodies=bodies,
        series=dict(t=[round(float(L.time[i]), 3) for i in I], head_deg=[round(float(ang[i]), 3) for i in I], button_mm=[round(float(1e3 * L.qpos[i, qb]), 4) for i in I],
                    hand_Nm=[round(float(th[max(0, i - 24):i + 1].mean()), 3) for i in I], pin_Nm=[round(float(-pin[max(0, i - 24):i + 1].mean()), 3) for i in I]))
json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items(): print(k, {a: b for a, b in v.items() if a != "series"})
