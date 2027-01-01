"""grasp.py RUN_DIR OUT.json [T_LOG]: geometry of the pinch at log time T_LOG in the plane across the closing direction of the fingers:
pinch force N, distance of the contact points from the grasp point P, lever arm, load torque about the closing axis per kg of mug, and the friction arm r = torque / (2 mu N) that each mug mass needs."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); t = float(sys.argv[3]) if len(sys.argv) > 3 else 8.5; i = int(np.searchsorted(L.time, t))
b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); o = L.names["key_bodies"].index("obj_main")
d = mujoco.MjData(m); d.qpos[:] = L.qpos[i]; mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d)
pads = [m.geom(g).id for g in range(m.ngeom) if "pad_collision" in (m.geom(g).name or "")]
ax = d.geom_xpos[pads[1]] - d.geom_xpos[pads[0]]; ax /= np.linalg.norm(ax)
s = L.contact_slice(i); N = {}; pts = []; mus = set(); P = np.zeros(3)
for a, c, f, p in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s]):
    k = c if m.geom_bodyid[a] == b else a if m.geom_bodyid[c] == b else None
    if k is None or "finger" not in (m.geom(k).name or ""): continue
    n = "finger1" if "finger1" in m.geom(k).name else "finger2"; N[n] = N.get(n, 0) + float(f[0]); P += f[0] * p
    mus.add(float(max(m.geom_friction[k, 0], m.geom_friction[a if k == c else c, 0]))); pts.append([m.geom(k).name, float(f[0]), p.copy()])
P /= sum(N.values()); com = d.xipos[b]; up = np.array([0, 0, 1.0]); e = np.cross(up, ax); e /= np.linalg.norm(e)
arm = com - P; per_kg = float(np.dot(np.cross(arm, [0, 0, -9.81]), ax)); Nm = sum(N.values()) / 2; mu = max(mus)
dist = []
for q in pts:
    e2 = q[2] - P; e2 -= ax * (e2 @ ax); dist.append(round(float(np.linalg.norm(e2)) * 1e3, 2)); q[2] = q[2].round(5).tolist()
out = dict(contact_distance_from_P_mm=dist, t_log=t, closing_axis=ax.round(4).tolist(), axis_tilt_from_horizontal_deg=round(float(np.degrees(np.arcsin(abs(ax[2])))), 1), N_fingers=N, contacts=pts, mu=mu,
    arm_horizontal_total_m=round(float(np.linalg.norm(arm[:2])), 4), lever_across_axis_m=round(abs(per_kg) / 9.81, 4), com_below_grasp_m=round(float(P[2] - com[2]), 4), pad_half_width_m=m.geom_size[pads[0]].tolist(),
    needed_friction_arm_mm={f"{M*1e3:.0f} g, N={n:.1f}": round(abs(per_kg) * M / (2 * mu * n) * 1e3, 2) for n in (Nm, 30, 70) for M in (m.body_mass[b], 0.15, 0.2, 0.3266)},
    load_torque_Nm={f"{M*1e3:.0f} g": round(abs(per_kg) * M, 4) for M in (m.body_mass[b], 0.15, 0.2, 0.3266)})
json.dump(out, open(sys.argv[2], "w"), indent=1); print(json.dumps(out, indent=1))
