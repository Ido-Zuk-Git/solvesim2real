"""From the logs of two runs (as is, corrected): every door's angle, the robot's contact force on it, and the torques about its hinge.
usage: run_door.py OUT.json AS_IS_RUN CORRECTED_RUN"""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
res = {}
for name, D in zip(("as_is", "corrected"), sys.argv[2:4]):
    L = rlr_log.Log(D); m = L.model(); d = mujoco.MjData(m); t = np.asarray(L.time)
    rob = np.array([(L.names["body"][m.geom_bodyid[g]] or "").startswith(("robot0", "gripper0", "mobilebase0")) for g in range(m.ngeom)])
    r = json.load(open(D + "/run.json"))
    res[name] = {"success": r["scene_metrics"]["success"], "door_open_min": r["scene_metrics"]["door_open_min"], "state_hash": r["state_hash"], "doors": {}}
    for jn in L.meta["door_joints"]:
        j = L.names["joint"].index(jn); b = m.jnt_bodyid[j]; dof = m.jnt_dofadr[j]; s = np.sign(m.jnt_range[j].sum()); sub = [b]
        for x in range(b + 1, m.nbody):
            if m.body_parentid[x] in sub: sub.append(x)
        mine = np.isin(m.geom_bodyid, sub); rows = []
        for k in range(0, len(t), 25):
            i = L.contact_slice(k); d.qpos[:] = L.qpos[k]; mujoco.mj_kinematics(m, d); ax, an = d.xaxis[j], d.xanchor[j]
            F = tr = tf = pen = 0.0
            for a in range(i.start, i.stop):
                g1, g2 = int(L.contact_geom1[a]), int(L.contact_geom2[a])
                if mine[g1] == mine[g2]: continue
                f = np.asarray(L.contact_frame[a]).reshape(3, 3).T @ np.asarray(L.contact_force[a])[:3]; f = -f if mine[g1] else f
                q = s * (ax @ np.cross(np.asarray(L.contact_pos[a]) - an, f)); o = g1 if mine[g2] else g2
                if rob[o]: tr += q; F += np.linalg.norm(f)
                else: tf += q; pen = max(pen, -float(L.contact_dist[a]) * 1e3)
            rows.append([round(float(t[k]), 3), round(float(np.degrees(s * L.qpos[k][m.jnt_qposadr[j]])), 3), round(F, 2), round(tr, 3), round(tf, 3),
                         round(float(-m.dof_damping[dof] * s * L.qvel[k][dof]), 3), round(pen, 3)])
        res[name]["doors"][jn] = {"columns": ["t_s", "angle_deg", "robot_force_N", "robot_torque_Nm", "frame_torque_Nm", "damper_torque_Nm", "frame_overlap_mm"], "rows": rows}
        a = np.array(rows)
        print(name, jn, "success", res[name]["success"], "max angle", a[:, 1].max(), "end", a[-1, 1])
        free = (a[:, 2] == 0) & (a[:, 1] > 3) & (a[:, 1] < 80); k = 0
        while k < len(a):                             # stretches of at least 0.5 s in which the robot does not touch the open door
            if free[k]:
                e = k
                while e + 1 < len(a) and free[e + 1]: e += 1
                if a[e, 0] - a[k, 0] >= 0.5: print(f"  untouched {a[k,0]:.2f}-{a[e,0]:.2f} s: {a[k,1]:.1f} -> {a[e,1]:.1f} deg")
                k = e
            k += 1
        for lo, hi in ((0, 6), (6, 11), (11, 17), (17, 29), (29, 40), (40, 60)):
            q = a[(a[:, 1] >= lo) & (a[:, 1] < hi) & (a[:, 5] < -0.2 * m.dof_damping[dof])]
            if len(q): print(f"  opening {lo}-{hi} deg: robot {q[:,3].mean():.2f}, frame {q[:,4].mean():.2f}, damper {q[:,5].mean():.2f} N m, overlap {q[:,6].max():.2f} mm")
json.dump(res, open(sys.argv[1], "w"))
