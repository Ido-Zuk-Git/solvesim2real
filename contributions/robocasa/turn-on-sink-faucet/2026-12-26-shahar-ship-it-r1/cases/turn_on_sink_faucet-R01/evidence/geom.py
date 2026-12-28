"""geom.py OUT.json RUN T [T ...]: geometry of the lever and the hand's contacts in the plane of the opening motion at run times T
(plane axes: e1 = the opening direction of the lever tip at angle 0, e2 = along the lever at angle 0; origin on the joint axis; mm)."""
import sys, json
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log, mujoco
out, run, ts = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]
g = rlr_log.Log(run); n = g.names; m = g.model(); pre = n["key_bodies"][0][:-6]; kb = n["key_bodies"].index(pre + "handle")
hb = n["body"].index(pre + "handle"); j = m.joint(pre + "handle_joint"); jt = m.joint(pre + "handle_temp_joint"); body = np.array(g.meta["geom_body"])
def pose(i):
    M = np.zeros(9); mujoco.mju_quat2Mat(M, g.body_xquat[i, kb]); return M.reshape(3, 3), g.body_xpos[i, kb]
R0, p0 = pose(0); ax = R0 @ j.axis; an = p0 + R0 @ j.pos
gs = [i for i in range(m.ngeom) if m.geom_bodyid[i] == hb and m.geom_contype[i]]
R = {"axis_world": ax.tolist(), "axis2_world": (R0 @ jt.axis).tolist(), "lever_geoms": [], "body_com_mm": (1e3 * (m.body_ipos[hb] - j.pos)).tolist(), "mass": float(m.body_mass[hb]), "times": {}}
far = 0; tip = None
for i in gs:
    M = np.zeros(9); mujoco.mju_quat2Mat(M, m.geom_quat[i]); M = M.reshape(3, 3); L = m.geom_size[i][1]
    for s in (-1, 1):
        e = m.geom_pos[i] + s * L * M[:, 2] - j.pos; r = np.linalg.norm(e - (e @ j.axis) * j.axis)
        if r > far: far, tip = r, e
    R["lever_geoms"].append({"type": int(m.geom_type[i]), "size_mm": (1e3 * m.geom_size[i]).tolist(), "pos_mm": (1e3 * (m.geom_pos[i] - j.pos)).tolist(), "axis": M[:, 2].tolist()})
R["tip_radius_mm"] = 1e3 * far; e2 = R0 @ tip; e2 -= (e2 @ ax) * ax; e2 /= np.linalg.norm(e2); e1 = np.cross(ax, e2); R["e1_world"], R["e2_world"] = e1.tolist(), e2.tolist()
for T in ts:
    i = int(np.argmin(abs(g.time - T))); cs = []
    M, p = pose(i); tp = M @ tip
    for c in range(g.contact_offset[i], g.contact_offset[i + 1]):
        a, b = g.contact_geom1[c], g.contact_geom2[c]
        if hb not in (body[a], body[b]): continue
        f = np.asarray(g.contact_frame[c]).reshape(3, 3).T @ g.contact_force[c][:3]; f = -f if body[a] == hb else f; r = g.contact_pos[c] - an
        o = int(b if body[a] == hb else a)
        cs.append({"hand_geom": m.geom(o).name, "hand_body": m.body(int(body[o])).name, "pos_mm": [1e3 * float(r @ e1), 1e3 * float(r @ e2), 1e3 * float(r @ ax)], "force_N": [float(f @ e1), float(f @ e2), float(f @ ax)]})
    R["times"][str(T)] = {"t": float(g.time[i]), "angle": float(g.qpos[i, n["qpos"].index(pre + "handle_joint")]), "tip_mm": [1e3 * float(tp @ e1), 1e3 * float(tp @ e2)], "contacts": cs}
json.dump(R, open(out, "w"), indent=1); print(json.dumps(R))
