"""How far the back edge of the door enters the carcass as it turns: by formula and by the engine's own collision check (no robot, no forces).
usage: geometry.py OUT.json RUN [DOOR]   (DOOR: 0 or 1, its place in the log's door_joints)"""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
L = rlr_log.Log(sys.argv[2]); m = L.model(); d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]
j = L.names["joint"].index(L.meta["door_joints"][int((sys.argv + ["0"])[3])]); qa = m.jnt_qposadr[j]; b = m.jnt_bodyid[j]; car = m.body_parentid[b]
s = np.sign(m.jnt_range[j].sum()); d.qpos[qa] = 0; mujoco.mj_forward(m, d)
R = d.xmat[car].reshape(3, 3); rel = lambda g: 1e3 * R.T @ (d.geom_xpos[g] - d.xanchor[j])
sub = [b]
for x in range(b + 1, m.nbody):
    if m.body_parentid[x] in sub: sub.append(x)
boxes = [g for g in range(m.ngeom) if m.geom_bodyid[g] in sub and m.geom_contype[g] and m.geom_type[g] == 6]
door = max(boxes, key=lambda g: np.prod(m.geom_size[g])); handle = [g for g in range(m.ngeom) if m.geom_bodyid[g] in sub and "handle" in (L.names["body"][m.geom_bodyid[g]] or "")]
side = max((g for g in range(m.ngeom) if m.geom_bodyid[g] == car and m.geom_contype[g] and abs(rel(g)[0]) < 1), key=lambda g: m.geom_size[g][2])
h = 1e3 * m.geom_size[door]; c = rel(door)
e = s * c[0] + h[0]; T = c[1] + h[1]; front = rel(side)[1] - 1e3 * m.geom_size[side][1]
out = {"door_width_mm": 2 * h[0], "door_height_mm": 2 * h[2], "door_thickness_mm": 2 * h[1], "e_hinge_to_door_edge_mm": e, "T_hinge_to_door_back_mm": T,
       "c_gap_door_back_to_carcass_mm": front - T, "handle_radius_mm": float(np.mean([abs(rel(g)[0]) for g in handle])) if handle else None, "handle_front_mm": float(np.mean([rel(g)[1] for g in handle])) if handle else None, "overlap": []}
for deg in range(0, 61):
    a = np.radians(deg); d.qpos[qa] = s * a; mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d); mujoco.mj_collision(m, d)
    p = [-1e3 * k.dist for k in d.contact[:d.ncon] if {int(m.geom_bodyid[k.geom1]), int(m.geom_bodyid[k.geom2])} & {int(car)} and (m.geom_bodyid[k.geom1] in sub) != (m.geom_bodyid[k.geom2] in sub)]
    out["overlap"].append({"deg": deg, "formula_mm": T * np.cos(a) + e * np.sin(a) - front, "engine_mm": max(p) if p else 0.0})
out = json.loads(json.dumps(out, default=float), parse_float=lambda x: round(float(x), 4)); json.dump(out, open(sys.argv[1], "w"), indent=1)
print({k: v for k, v in out.items() if k != "overlap"}); print([(o["deg"], round(o["formula_mm"], 2), round(o["engine_mm"], 2)) for o in out["overlap"][::4]])
