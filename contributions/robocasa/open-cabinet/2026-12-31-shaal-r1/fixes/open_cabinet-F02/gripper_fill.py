"""How far each gripper's contact shape stands in front of its drawn surface. usage: gripper_fill.py OUT.json
For every moving body with both, parallel rays 1.5 mm apart along +-x, +-y, +-z hit the drawn mesh and the convex contact geoms (as MuJoCo collides them): depth of the filled space."""
import json, sys
import mujoco, numpy as np
from scipy.spatial import ConvexHull
from robosuite.models.grippers import GRIPPER_MAPPING
def pts(m, g):
    t, s = m.geom_type[g], m.geom_size[g]
    if t == 7: i = m.geom_dataid[g]; a = m.mesh_vertadr[i]; v = m.mesh_vert[a : a + m.mesh_vertnum[i]].astype(float)
    elif t == 6: v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s
    else:  # sphere, capsule, cylinder, ellipsoid: points on the surface
        u = np.random.default_rng(0).normal(size=(400, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
        if t == 2: v = u * s[0]
        elif t == 4: v = u * s
        elif t == 3: v = u * s[0] + np.sign(u[:, 2:]) * [0, 0, s[1]]
        else: w = u[:, :2] / np.linalg.norm(u[:, :2], axis=1)[:, None] * s[0]; v = np.c_[np.r_[w, w], np.r_[np.full(400, s[1]), np.full(400, -s[1])]]
    R = np.zeros(9); mujoco.mju_quat2Mat(R, m.geom_quat[g]); return v @ R.reshape(3, 3).T + m.geom_pos[g]
def tri(m, g):
    i = m.geom_dataid[g]; a = m.mesh_faceadr[i]; return pts(m, g)[m.mesh_face[a : a + m.mesh_facenum[i]]]
def first(T, o, ax):  # first hit of rays o + t e_ax (o at -1 m) with triangles
    u, w = [k for k in range(3) if k != ax]; best = np.full(len(o), np.inf)
    for A, B, C in T:
        d = (B[u] - A[u]) * (C[w] - A[w]) - (B[w] - A[w]) * (C[u] - A[u])
        if abs(d) < 1e-14: continue
        b = ((o[:, 0] - A[u]) * (C[w] - A[w]) - (o[:, 1] - A[w]) * (C[u] - A[u])) / d; c = ((B[u] - A[u]) * (o[:, 1] - A[w]) - (B[w] - A[w]) * (o[:, 0] - A[u])) / d
        k = (b >= 0) & (c >= 0) & (b + c <= 1); best[k] = np.minimum(best[k], (A[ax] + b * (B[ax] - A[ax]) + c * (C[ax] - A[ax]))[k])
    return best
res = {}
for n, cls in GRIPPER_MAPPING.items():
    if n is None: continue
    try: m = mujoco.MjModel.from_xml_string(cls().get_xml())
    except Exception as x: res[n] = str(x)[:80]; continue
    for b in range(1, m.nbody):
        gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b or (m.body_parentid[m.geom_bodyid[g]] == b and m.body_jntnum[m.geom_bodyid[g]] == 0)]
        vis = [g for g in gs if m.geom_contype[g] == 0 and m.geom_conaffinity[g] == 0 and m.geom_type[g] == 7]; col = [g for g in gs if m.geom_contype[g] or m.geom_conaffinity[g]]
        if not vis or not col or m.body_jntnum[b] == 0: continue
        off = lambda g: m.body_pos[m.geom_bodyid[g]] if m.geom_bodyid[g] != b else 0
        V = np.concatenate([tri(m, g) + off(g) for g in vis]); H = []
        for g in col: p = pts(m, g) + off(g); H.append(p[ConvexHull(p).simplices])
        H = np.concatenate(H); out = {}
        for ax in range(3):
            u, w = [k for k in range(3) if k != ax]; lo, hi = V.reshape(-1, 3).min(0), V.reshape(-1, 3).max(0)
            o = np.stack(np.meshgrid(np.arange(lo[u], hi[u], .0015), np.arange(lo[w], hi[w], .0015)), -1).reshape(-1, 2)
            for sgn in (1, -1):
                S = np.array([1.0, 1, 1]); S[ax] = sgn; a, c = first(V * S, o, ax), first(H * S, o, ax); k = np.isfinite(a) & np.isfinite(c)
                if k.sum() > 20: f = np.clip(a[k] - c[k], 0, None); out["%s%s" % ("+-"[sgn < 0], "xyz"[ax])] = (round(1e3 * float(np.percentile(f, 95)), 1), round(float((f > .005).mean()), 2))
        key = max(out, key=lambda k: out[k][1]); res.setdefault(n, {})[m.body(b).name] = dict(side=key, p95_mm=out[key][0], share_over_5mm=out[key][1])
for n, r in res.items(): print(n, r if isinstance(r, str) else {k: (v["side"], v["p95_mm"], v["share_over_5mm"]) for k, v in r.items()})
json.dump(res, open(sys.argv[1], "w"), indent=1)
