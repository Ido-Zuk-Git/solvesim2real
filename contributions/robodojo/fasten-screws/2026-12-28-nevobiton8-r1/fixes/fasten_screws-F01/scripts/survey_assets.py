"""survey_assets.py LAYERS_DIR   physics settings of every collider that names an SDF, or whose approximation is sdf, in RoboDojo's objects (needs the USD library: usdenv.sh)."""
import collections, glob, os, sys
from pxr import Usd, UsdGeom
R = collections.defaultdict(list); T = collections.Counter(); C = collections.Counter(); seen = set(); art = collections.defaultdict(set)
for f in sorted(glob.glob(sys.argv[1] + "/**/*.usd*", recursive=True)):
    if not os.path.isfile(f): continue
    st = Usd.Stage.Open(f, Usd.Stage.LoadAll)
    if not st: continue
    rel = "/".join(os.path.relpath(f, sys.argv[1]).split("/")[:3]); cat = "/".join(rel.split("/")[:2]); seen.add(rel)
    for p in Usd.PrimRange(st.GetPseudoRoot(), Usd.TraverseInstanceProxies()):
        g = lambda n: p.GetAttribute(n).Get() if p.HasAttribute(n) and p.GetAttribute(n).HasAuthoredValue() else None
        for n in ("physxArticulation:solverPositionIterationCount", "physxRigidBody:solverPositionIterationCount"):
            if g(n) is not None: art[(n, g(n))].add(cat)
        S = str(p.GetMetadata("apiSchemas")); ap = g("physics:approximation")
        if "PhysicsCollisionAPI" not in S and "CollisionAPI" not in S: continue
        co = g("physxCollision:contactOffset"); co = None if co is None else round(co, 6); T[(ap, co)] += 1; C[(ap, co, cat)] += 1
        if ap == "sdf" or "SDF" in S or g("physxSDFMeshCollision:sdfResolution"):
            m = UsdGeom.Mesh(p); P = m.GetPointsAttr().Get() if m else None; e = None
            if P: import numpy as np; q = np.asarray(P); e = round(float((q.max(0) - q.min(0)).max()), 4)
            R[(ap, "api" if "SDF" in S else "-", g("physxSDFMeshCollision:sdfResolution"), co)].append((rel, e))
print(len(seen), "objects"); print("approximation, contact offset: colliders"); [print("  ", k, n) for k, n in T.most_common(40)]
print("colliders that name an SDF: (approximation, SDF API, resolution, contact offset)")
for k, v in sorted(R.items(), key=str): c = collections.Counter("/".join(r.split("/")[:2]) for r, _ in v); print("  ", k, len(v), dict(c), "extent", sorted({e for _, e in v if e})[:6])
print("solver iterations in the assets"); [print("  ", k, sorted(v)[:30]) for k, v in art.items()]
