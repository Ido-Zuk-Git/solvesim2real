"""moment.py RUN T OUT.json: everything on the knob at one instant (the step nearest to T), from the log:
each finger's patches (N, T, moments about the axis), the torque balance of the joint, geometry in the knob's frame."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); T = float(sys.argv[2]); j = int(np.argmin(abs(L.time - T)))
nm = lambda b: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(b))
bid = [i for i in range(m.nbody) if nm(i) == L.names["key_bodies"][0]][0]; jid = m.body_jntadr[bid]; dof = m.jnt_dofadr[jid]
d = mujoco.MjData(m); d.qpos[:] = L.qpos[j]; mujoco.mj_forward(m, d); ax, anc = d.xaxis[jid].copy(), d.xanchor[jid].copy()
o = L.contact_offset; out = {"run": sys.argv[1], "t": float(L.time[j]), "knob_deg": float(np.degrees(L.knob_angle[j])), "axis": ax.tolist(), "anchor": anc.tolist(), "contacts": []}
for i in range(o[j], o[j+1]):
    a, b = L.contact_geom1[i], L.contact_geom2[i]
    if bid not in (m.geom_bodyid[a], m.geom_bodyid[b]): continue
    s = 1. if m.geom_bodyid[b] == bid else -1.; F, R = L.contact_force[i], L.contact_frame[i].reshape(3, 3)
    fn, ft = s*F[0]*R[0], s*(F[1]*R[1] + F[2]*R[2]); r = L.contact_pos[i] - anc
    out["contacts"].append({"finger_geom": L.names["geom"][a if s > 0 else b], "knob_geom": L.names["geom"][b if s > 0 else a], "pos_rel_axis_mm": (1e3*r).round(3).tolist(), "normal_on_knob": (s*R[0]).round(4).tolist(),
        "N": float(F[0]), "T": float(np.hypot(F[1], F[2])), "friction_on_knob": ft.round(3).tolist(), "mu": float(L.contact_friction[i][0]),
        "torsional_Nm": float(F[3]), "moment_towards_off_normal": float(-ax @ np.cross(r, fn)), "moment_towards_off_friction": float(-ax @ np.cross(r, ft)), "moment_towards_off_torsion": float(-ax @ (s*F[3]*R[0]))})
q = d.xquat
out["joint"] = {"qvel_deg_s": float(np.degrees(L.qvel[j, dof])), "qacc_rad_s2": float(L.qacc[j, dof]), "qfrc_constraint": float(L.qfrc_constraint[j, dof]), "qfrc_passive": float(L.qfrc_passive[j, dof]),
    "M": float(m.dof_armature[dof]), "frictionloss": float(m.dof_frictionloss[dof]), "damping": float(m.dof_damping[dof])}
out["finger_actuator_force"] = {n: float(L.actuator_force[j, k]) for k, n in enumerate(L.names["actuator"]) if "finger" in n}
out["geoms"] = [{"name": L.names["geom"][g], "type": int(m.geom_type[g]), "half_size_mm": (1e3*m.geom_size[g]).round(3).tolist(), "pos_rel_axis_mm": (1e3*(d.geom_xpos[g]-anc)).round(3).tolist(), "mat": d.geom_xmat[g].round(4).tolist()}
    for g in range(m.ngeom) if (m.geom_bodyid[g] == bid and m.geom_contype[g] + m.geom_conaffinity[g] > 0) or "_pad_collision" in L.names["geom"][g]]
json.dump(out, open(sys.argv[3], "w"), indent=1); print(json.dumps(out))
