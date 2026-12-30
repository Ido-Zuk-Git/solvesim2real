"""Axial section (radius against height at one angle) of the bolt's thread and of the nut's, from the collision meshes the simulator loads, and the
thread's pitch and lead.  usage: section.py EXPORT OUT.json   (needs the USD library: see case.md, reproduce)"""
import sys, json, numpy as np
from pxr import Usd, UsdGeom
r = sys.argv[1] + "/Assets/Object/RoboDojo/"
def tri(f, path):
    st = Usd.Stage.Open(f); p = st.GetPrimAtPath(path); T = np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(p)); m = UsdGeom.Mesh(p)
    X = (np.asarray(m.GetPointsAttr().Get()) @ T[:3, :3] + T[3, :3]) * 1e3; return X, np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1, 3)
def sample(X, F, c, n=1500000):
    T = X[F]; g = np.random.default_rng(0); A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); k = g.choice(len(T), n, p=A / A.sum())
    u = np.sqrt(g.random(n)); v = g.random(n); S = (1 - u)[:, None] * T[k, 0] + (u * (1 - v))[:, None] * T[k, 1] + (u * v)[:, None] * T[k, 2] - [c[0], c[1], 0]
    return np.hypot(S[:, 0], S[:, 1]), np.arctan2(S[:, 1], S[:, 0]), S[:, 2]
B, bf = tri(r + "Geometry/factory_bolt/00000/object.usdz", "/root/collision/model"); N, nf = tri(r + "Rigid/factory_nut/00000/object.usdz", "/root/collision/collisions")
c0 = [(N[:, i].min() + N[:, i].max()) / 2 for i in (0, 1)]; w = N[np.hypot(N[:, 0] - c0[0], N[:, 1] - c0[1]) < 11.2]; cn = [(w[:, i].min() + w[:, i].max()) / 2 for i in (0, 1)]
print("nut hole centre (mm)", np.round(cn, 3))
out = {}
for name, X, F, c, rmax, lo, hi in (("bolt", B, bf, (0, 0), 12.6, B[:, 2].max() - 24, B[:, 2].max() - 3), ("nut", N, nf, cn, 12.6, N[:, 2].min() + 2.5, N[:, 2].max() - 2.5)):
    rr, a, z = sample(X, F, c); m = (rr < rmax) & (z > lo) & (z < hi); R, A, H = rr[m][:60000], a[m][:60000], z[m][:60000]
    best = max((abs(np.mean((R - R.mean()) * np.exp(1j * (2 * np.pi * H * s / L - h * s * A)))), s, h, L) for s in (1, 2) for h in (1, -1) for L in np.arange(2, 4, .01))
    print(f"{name}: strongest helix {best[1]} start(s), lead {best[3]:.3f} mm; radius 0.5 % {np.percentile(R, .5):.2f}, 99.5 % {np.percentile(R, 99.5):.2f} mm")
    s = (np.abs(a) < 0.03) & (rr < 13.5); o = np.argsort(z[s]); zz, rz = z[s][o], rr[s][o]; g = np.arange(zz.min(), zz.max(), .1)
    out[name] = [[round(float(x), 2), round(float(np.median(rz[(zz >= x) & (zz < x + .1)])), 3)] for x in g if ((zz >= x) & (zz < x + .1)).any()]
json.dump(out, open(sys.argv[2], "w"))
