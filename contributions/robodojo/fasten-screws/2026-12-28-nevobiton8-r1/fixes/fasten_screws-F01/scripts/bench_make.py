"""bench_make.py BOLT.usdz NUT.usdz OUT_DIR NAME SEED NFREE 'JSON {variant: options}'   nuts on bolts, several variants side by side in one scene (no GPU).
options: bolt = shipped|sdf|none; mb, mn: contact offset of bolt, nut (m); rb, rn: SDF resolution; fb, fn: sdfTriangleCountReductionFactor; remb, remn: sdfEnableRemeshing;
depen: max depenetration velocity; ns: nut scale; mass: of the nut, kg (0.05). Scene options (key "_scene"): iters, dt handled by the runner, part, plus any physxScene attribute under "attrs".
Scene option "push": list of pushes in N; -P: screwed down at 2.5 turns/s from 0.3 to 2.4 s with 0.5 N, then pushed with P N (use --T 3.2).
1000+F: a 2 kg plate on the nut, pushed with F N (the weight of an arm behind the push).
Each variant: NFREE random free starts (0-1.5 mm off centre, 0-15 deg tilt; same list for each), then 24 upright nuts per push of PUSH."""
import sys, os, math, json, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, Sdf, Gf
bolt, nut, out, name, seed, nfree, var = sys.argv[1:8]; seed, nfree, var = int(seed), int(nfree), json.loads(var); os.makedirs(out, exist_ok=True)
AXIS_X, NUT_BOTTOM, BOLT_TOP, GAP = -0.000295, -0.0086419, 0.0525, 0.0003; PUSH = [20, 40, 80, 160, 320, 640]; T = Sdf.ValueTypeNames
scene = var.pop("_scene", {})
def flat(src, dst):
    st = Usd.Stage.Open(Usd.Stage.Open(src).Flatten())
    if st.GetPrimAtPath("/Render"): st.RemovePrim("/Render")
    if "bolt" in dst: UsdPhysics.RigidBodyAPI(st.GetPrimAtPath("/root")).GetRigidBodyEnabledAttr().Set(False)
    st.GetRootLayer().Export(dst)
bf, nf = f"{out}/bolt.usdc", f"{out}/nut.usdc"
if not os.path.exists(bf): flat(bolt, bf); flat(nut, nf)
g = np.random.default_rng(seed); L = []
for _ in range(nfree):
    yaw, od, td = g.uniform(0, 2 * math.pi, 3); o = g.uniform(0, 0.0015); L.append((yaw, o * math.cos(od), o * math.sin(od), math.radians(g.uniform(0, 15)), td, 0))
for p in scene.get("push", PUSH): L += [(math.radians(30 * (i % 12)), 0.0009 * (i // 12), 0.0, 0.0, 0.0, p) for i in range(24)]
st = Usd.Stage.CreateNew(f"{out}/{name}.usda"); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, "Z"); UsdPhysics.SetStageKilogramsPerUnit(st, 1)
st.SetDefaultPrim(UsdGeom.Xform.Define(st, "/World").GetPrim())
sc = UsdPhysics.Scene.Define(st, "/physicsScene"); sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81); q = sc.GetPrim()
q.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(["PhysxSceneAPI", "MaterialBindingAPI"]))
A = [("solverType", T.Token, "TGS"), ("enableGPUDynamics", T.Bool, not scene.get("cpu", False)), ("broadphaseType", T.Token, "MBP" if scene.get("cpu") else "GPU"), ("timeStepsPerSecond", T.UInt, 250),
     ("enableCCD", T.Bool, False), ("enableStabilization", T.Bool, False), ("bounceThreshold", T.Float, 0.5), ("frictionOffsetThreshold", T.Float, 0.04), ("frictionCorrelationDistance", T.Float, 0.025),
     ("minPositionIterationCount", T.UInt, 1), ("maxPositionIterationCount", T.UInt, 255), ("minVelocityIterationCount", T.UInt, 0), ("maxVelocityIterationCount", T.UInt, 255),
     ("gpuCollisionStackSize", T.UInt, 1500000000), ("gpuMaxRigidContactCount", T.UInt, 8388608), ("gpuMaxRigidPatchCount", T.UInt, 655360)]
KNOWN = {k for k, _, _ in A}; A += [(k, T.Bool if isinstance(v, bool) else T.UInt if isinstance(v, int) else T.Float, v) for k, v in scene.get("attrs", {}).items() if k not in KNOWN]
for k, t, v in A: q.CreateAttribute("physxScene:" + k, t).Set(scene.get("attrs", {}).get(k, v))
mat = UsdShade.Material.Define(st, "/World/mat"); a = UsdPhysics.MaterialAPI.Apply(mat.GetPrim()); a.CreateStaticFrictionAttr(0.5); a.CreateDynamicFrictionAttr(0.5); a.CreateRestitutionAttr(0.0)
UsdShade.MaterialBindingAPI(q).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
D = UsdGeom.XformOp.PrecisionDouble
def place(prim, t, rot=None, s=1.0):
    x = UsdGeom.Xformable(prim)
    for n in ("translate", "rotateXYZ", "orient", "scale"):
        if prim.HasAttribute("xformOp:" + n): prim.GetAttribute("xformOp:" + n).Block()
    x.ClearXformOpOrder(); x.AddTranslateOp(D, "place").Set(Gf.Vec3d(*map(float, t))); x.AddOrientOp(D, "place").Set(rot or Gf.Quatd(1, 0, 0, 0)); x.AddScaleOp(D, "place").Set(Gf.Vec3d(s, s, s))
def shape(p, res, fac, rem, margin):
    for k, t, v in [("physxSDFMeshCollision:sdfResolution", T.Int, res), ("physxSDFMeshCollision:sdfTriangleCountReductionFactor", T.Float, fac),
                    ("physxSDFMeshCollision:sdfEnableRemeshing", T.Bool, rem), ("physxCollision:contactOffset", T.Float, margin)]:
        if v is not None: p.CreateAttribute(k, t).Set(v)
W = 24; meta = []; k = 0
for vn, o in var.items():
    ns = o.get("ns", 1.0)
    for yaw, ox, oy, tilt, td, push in L:
        bx, by = 0.15 * (k % W), 0.15 * (k // W); b = st.DefinePrim(f"/World/bolt_{k:04d}"); b.GetReferences().AddReference("./bolt.usdc"); place(b, (bx, by, 0))
        bc = st.OverridePrim(b.GetPath().AppendPath("collision/model"))
        if o.get("bolt", "shipped") != "shipped": bc.CreateAttribute("physics:approximation", T.Token).Set(o["bolt"])
        shape(bc, o.get("rb"), o.get("fb"), o.get("remb"), o.get("mb"))
        n = st.DefinePrim(f"/World/nut_{k:04d}"); n.GetReferences().AddReference("./nut.usdc")
        shape(st.OverridePrim(n.GetPath().AppendPath("collision/collisions")), o.get("rn"), o.get("fn"), o.get("remn"), o.get("mn"))
        q1 = Gf.Quatd(math.cos(tilt / 2), math.sin(tilt / 2) * math.cos(td), math.sin(tilt / 2) * math.sin(td), 0) * Gf.Quatd(math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
        c = Gf.Rotation(q1).TransformDir(Gf.Vec3d(AXIS_X * ns, 0, NUT_BOTTOM * ns)); lift = 0.0135 * math.sin(tilt) + scene.get("gap", GAP)
        place(n, (bx + ox - c[0], by + oy - c[1], BOLT_TOP + lift - c[2]), q1, ns)
        if o.get("nb"): [x.CreateAttribute("physxSDFMeshCollision:sdfNarrowBandThickness", T.Float).Set(o["nb"]) for x in (bc, st.GetPrimAtPath(n.GetPath().AppendPath("collision/collisions")))]
        if "iters" in scene: n.CreateAttribute("physxRigidBody:solverPositionIterationCount", T.Int).Set(scene["iters"])
        if "depen" in o: n.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", T.Float).Set(o["depen"])
        UsdPhysics.MassAPI.Apply(n).CreateMassAttr(o.get("mass", 0.05)); UsdShade.MaterialBindingAPI.Apply(n).Bind(mat, UsdShade.Tokens.strongerThanDescendants, "physics")
        for k_ in ("vel", "ldamp", "adamp"):
            if k_ in o: n.CreateAttribute({"vel": "physxRigidBody:solverVelocityIterationCount", "ldamp": "physxRigidBody:linearDamping", "adamp": "physxRigidBody:angularDamping"}[k_], T.Int if k_ == "vel" else T.Float).Set(o[k_])
        if push >= 1000:
            h = UsdGeom.Cube.Define(st, f"/World/hand_{k:04d}"); h.CreateSizeAttr(1.0); hp = h.GetPrim(); place(hp, (bx, by, BOLT_TOP + GAP + 0.0191 + 0.0051)); hp.GetAttribute("xformOp:scale:place").Set(Gf.Vec3d(0.04, 0.04, 0.01))
            UsdPhysics.CollisionAPI.Apply(hp); UsdPhysics.RigidBodyAPI.Apply(hp); UsdPhysics.MassAPI.Apply(hp).CreateMassAttr(2.0); UsdShade.MaterialBindingAPI.Apply(hp).Bind(mat, UsdShade.Tokens.strongerThanDescendants, "physics")
        meta.append([vn, push, bx, by, ns]); k += 1
st.Save(); json.dump({"items": meta, "bolt_top": BOLT_TOP, "nut_bottom": NUT_BOTTOM, "variants": var, "scene": scene}, open(f"{out}/{name}.json", "w")); print("wrote", name, k)
