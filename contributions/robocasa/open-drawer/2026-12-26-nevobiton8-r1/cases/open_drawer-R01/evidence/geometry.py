"""geometry.py RUN_DIR OUT.json T [T ...]: at run times T (s), the hand and the handle in the drawer's axes (origin: centre of the handle body;
p: opening direction, z: up, w: along the drawer's face), mm: outlines (convex hulls in the p-z plane) of handle, fingers and drawer front, the contact
points of the fingers on the drawer with the force on the drawer (N), and the closing direction of finger 1."""
import json, sys
import numpy as np
from scipy.spatial import ConvexHull
sys.path.insert(0, "sim/tools"); import log
L = log.Log(sys.argv[1]); a, D = L.a, L.desc["drawer"]; m = L.model(); G, B = L.names["geom"], L.names["body"]; q = L.qpos(D + "_slidejoint")
def pts(i, d):
    t, s = m.geom_type[i], m.geom_size[i]
    if t == 7:
        k = m.geom_dataid[i]; v = m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]]
    elif t == 6: v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s
    else:
        r, h = s[0], (s[1] if t in (3, 5) else 0) + (s[0] if t in (2, 3) else 0); u = np.linspace(0, 6.2832, 24); v = np.array([[r * np.cos(x), r * np.sin(x), z] for x in u for z in (-h, h)])
    return v @ d.geom_xmat[i].reshape(3, 3).T + d.geom_xpos[i]
out = {}
j = L.names["joint"].index(D + "_slidejoint")
for T in map(float, sys.argv[3:]):
    k = int(round(T / float(m.opt.timestep))); d = L.data(k); p = -d.xaxis[j].copy(); w = np.cross([0, 0, 1], p)
    hb = next(i for i, n in enumerate(B) if n.startswith(D) and "handle" in n); O = d.xpos[hb].copy(); f = lambda x: (np.atleast_2d(x) - O) @ np.array([p, w, [0, 0, 1]]).T * 1e3
    r = dict(opening_mm=float(-a["qpos"][k, q] * 1e3), shapes=[], contacts=[])
    for i in range(m.ngeom):
        n = B[m.geom_bodyid[i]]; kind = "handle" if m.geom_bodyid[i] == hb else "front" if n == D + "_door_main" else "finger1" if "leftfinger" in n or "joint1_tip" in n else "finger2" if "rightfinger" in n or "joint2_tip" in n else "box" if n == D + "_inner_box" else "cabinet" if n == D + "_main" else None
        if not kind or not (m.geom_contype[i] or m.geom_conaffinity[i]): continue
        v = f(pts(i, d)); h = ConvexHull(v[:, [0, 2]]).vertices
        r["shapes"].append(dict(kind=kind, name=G[i], hull=[[round(float(x), 1), round(float(z), 1)] for x, z in v[h][:, [0, 2]]], w=[round(float(v[:, 1].min()), 1), round(float(v[:, 1].max()), 1)]))
    s = L.contacts(k)
    for (x, y), F, fr, P in zip(a["contact_geom"][s], a["contact_force"][s], a["contact_frame"][s], a["contact_pos"][s]):
        bx, by = B[m.geom_bodyid[x]], B[m.geom_bodyid[y]]
        if ("gripper0" in bx) == ("gripper0" in by) or not (bx.startswith(D) or by.startswith(D)): continue
        W = np.array(fr).reshape(3, 3); sg = 1 if by.startswith(D) else -1; tot = W.T @ F[:3] * sg; nn = W[0] * F[0] * sg; R = np.array([p, w, [0, 0, 1]])
        r["contacts"].append(dict(finger=G[x] if "gripper0" in bx else G[y], on=G[y] if "gripper0" in bx else G[x], pos=[round(float(c), 1) for c in f(P)[0]], normal_N=round(float(F[0]), 2), friction_N=round(float(np.hypot(F[1], F[2])), 2),
            force_pwz=[round(float(c), 2) for c in R @ tot], normal_pwz=[round(float(c), 2) for c in R @ nn]))
    fj = L.names["joint"].index("gripper0_right_finger_joint1"); r["finger_axis_pwz"] = [round(float(c), 3) for c in np.array([p, w, [0, 0, 1]]) @ d.xaxis[fj]]
    out[T] = r
    print(T, {k: v for k, v in r.items() if k != "shapes"})
json.dump(out, open(sys.argv[2], "w"))
