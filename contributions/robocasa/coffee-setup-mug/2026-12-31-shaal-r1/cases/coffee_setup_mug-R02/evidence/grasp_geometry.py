"""grasp_geometry.py RUN_DIR OUT.json T_LOG: geometry of the pinch at log time T_LOG, in the vertical plane across the closing direction of
the fingers (x horizontal from the pinch point P towards the mug's centre of mass C, z up): the contact points between fingers and mug,
their distance a from P, the lever arm d, the load torque T = m g d, and the outline box of the visible mug. Lengths in mm."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); i = int(np.searchsorted(L.time, float(sys.argv[3]))); d = mujoco.MjData(m); d.qpos[:] = L.qpos[i]
mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d); b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "obj_main")
pads = [g for g in range(m.ngeom) if "pad_collision" in (m.geom(g).name or "")]; ax = d.geom_xpos[pads[1]] - d.geom_xpos[pads[0]]; ax /= np.linalg.norm(ax)
pts = []; s = L.contact_slice(i)
for a, c, f, p in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s]):
    k = c if m.geom_bodyid[a] == b else a if m.geom_bodyid[c] == b else None
    if k is None or "finger" not in (m.geom(k).name or ""): continue
    pts.append((m.geom(k).name, float(f[0]), float(max(m.geom_friction[k, 0], m.geom_friction[a if k == c else c, 0])), p.copy()))
P = sum(f * p for _, f, _, p in pts) / sum(f for _, f, _, _ in pts); arm = d.xipos[b] - P
e = np.cross([0, 0, 1.0], ax); e /= np.linalg.norm(e); e *= np.sign(arm @ e); u = np.cross(ax, e); u *= np.sign(u[2])
flat = lambda p: [round(float((p - P) @ e) * 1e3, 1), round(float((p - P) @ u) * 1e3, 1)]
V = []
for g in range(m.ngeom):
    if m.geom_bodyid[g] == b and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH and m.geom_group[g] == 1:
        k = m.geom_dataid[g]; v = m.mesh_vert[m.mesh_vertadr[k]: m.mesh_vertadr[k] + m.mesh_vertnum[k]]; V.append(v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g])
V = np.vstack(V); X, Z, Y = (V - P) @ e * 1e3, (V - P) @ u * 1e3, (V - P) @ ax * 1e3
near = (np.hypot(X, Z) < 8); mass = float(m.body_mass[b]); lev = abs(float(np.dot(np.cross(arm, [0, 0, -1.0]), ax)))
r = dict(log_time_s=float(sys.argv[3]), mass_kg=round(mass, 4), weight_N=round(mass * 9.81, 3), lever_d_mm=round(lev * 1e3, 1), load_torque_Nm=round(mass * 9.81 * lev, 4),
         com_from_P=flat(d.xipos[b]), mug_x_range=[round(float(X.min()), 1), round(float(X.max()), 1)], mug_z_range=[round(float(Z.min()), 1), round(float(Z.max()), 1)],
         handle_thickness_at_P=round(float(np.ptp(Y[near])), 1) if near.any() else None, pad_half_size_mm=(m.geom_size[pads[0]] * 1e3).tolist(),
         contacts=[dict(finger=n, force_N=round(f, 2), mu=mu, xz=flat(p), a_mm=round(float(np.hypot(*flat(p))), 1)) for n, f, mu, p in pts])
F = sum(c["force_N"] for c in r["contacts"]); a = sum(c["force_N"] * c["a_mm"] for c in r["contacts"]) / F
r["squeeze_axis_tilt_deg"] = round(float(np.degrees(np.arcsin(abs(ax[2])))), 1); r["mean_a_mm"] = round(a, 2); r["squeeze_N"] = round(F / 2, 2)
r["squeeze_needed_N"] = round(mass * 9.81 * lev / (2 * max(c["mu"] for c in r["contacts"]) * a / 1e3), 2)  # least squeeze whose friction balances the load torque
json.dump(r, open(sys.argv[2], "w"), indent=1); print(json.dumps(r))
