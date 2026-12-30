"""Builds the test scenes from RoboDojo's shipped nut and bolt (needs usd-core, numpy; no GPU).
usage: make_scenes.py factory_bolt/object.usdz factory_nut/object.usdz OUT_DIR
Each scene: 24 nuts released on 24 bolt tips, gravity only: 12 angles x sideways offset 0 / 0.9 mm (the logged placing error)."""
import sys, os, math, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, Sdf, Gf, Vt
bolt, nut, out = sys.argv[1:4]; RAND = int(sys.argv[4]) if len(sys.argv) > 4 else 0   # optional: N random starts
os.makedirs(out, exist_ok=True)
AXIS_X, NUT_BOTTOM, BOLT_TOP, GAP = -0.000295, -0.0086419, 0.0525, 0.0003
PITCH_FIX = 1.5 / 1.47
VARIANTS = {  # name: (bolt collision, nut scale, GPU physics)
    "as_shipped": ("shipped", 1.0, True), "a_cpu": ("shipped", 1.0, False), "c_cpu": ("none", 1.0, False), "b_welded": ("welded", 1.0, True),
    "c_unsimplified": ("none", 1.0, True), "d_bolt_sdf": ("sdf", 1.0, True), "e_sdf_pitch_fixed": ("sdf", PITCH_FIX, True),
    # follow-ups on the shipped parts: solver iterations, contact margin (shipped: 10 mm); then all changes together
    "f_iter192": ("shipped", 1.0, True, {"iters": 192}), "f_iter32": ("shipped", 1.0, True, {"iters": 32}), "f_iter64": ("shipped", 1.0, True, {"iters": 64}), "g_margin1mm": ("shipped", 1.0, True, {"margin": 0.001}),
    "h_iter192_margin1mm": ("shipped", 1.0, True, {"iters": 192, "margin": 0.001}), "k_all_gpu": ("shipped", 1.0, True, {"iters": 192, "margin": 0.001, "part": 1}),
    "g2": ("shipped", 1.0, True, {"margin": 0.002}), "m2": ("shipped", 1.0, True, {"iters": 192, "margin": 0.002}), "m3": ("shipped", 1.0, True, {"iters": 192, "margin": 0.003}), "m5": ("shipped", 1.0, True, {"iters": 192, "margin": 0.005}), "f_iter16": ("shipped", 1.0, True, {"iters": 16}), "it255": ("shipped", 1.0, True, {"iters": 255}),
    "cpu_all": ("shipped", 1.0, False, {"iters": 192, "margin": 0.001, "part": 1}), "p_part1": ("shipped", 1.0, True, {"part": 1}), "fp_iter192_part1": ("shipped", 1.0, True, {"iters": 192, "part": 1}), "gp_margin1mm_part1": ("shipped", 1.0, True, {"margin": 0.001, "part": 1}),
    "i_all": ("sdf", PITCH_FIX, True, {"iters": 192, "margin": 0.001}), "i_all_cpu": ("sdf", PITCH_FIX, False, {"iters": 192, "margin": 0.001}), "e_cpu": ("sdf", PITCH_FIX, False), "j_cpu_margin1mm": ("shipped", 1.0, False, {"margin": 0.001})}
if os.environ.get("ONLY"): VARIANTS = {k: v for k, v in VARIANTS.items() if k in os.environ["ONLY"].split(",")}
SEED = int(os.environ.get("SEED", "1"))

def flat(src, name, edit=None):
    layer = Usd.Stage.Open(src).Flatten(); st = Usd.Stage.Open(layer)
    if st.GetPrimAtPath("/Render"): st.RemovePrim("/Render")
    if edit: edit(st)
    st.GetRootLayer().Export(os.path.join(out, name)); return name

def bolt_edit(mode):
    def f(st):
        root = st.GetPrimAtPath("/root"); UsdPhysics.RigidBodyAPI(root).GetRigidBodyEnabledAttr().Set(False)  # as GeometryObject does
        p = st.GetPrimAtPath("/root/collision/model"); m = UsdGeom.Mesh(p)
        if mode in ("none", "sdf"): UsdPhysics.MeshCollisionAPI(p).GetApproximationAttr().Set(mode)
        if mode == "welded":
            P = np.asarray(m.GetPointsAttr().Get()); I = np.asarray(m.GetFaceVertexIndicesAttr().Get())
            assert set(m.GetFaceVertexCountsAttr().Get()) == {3}
            u, first, inv = np.unique(P.round(7), axis=0, return_index=True, return_inverse=True)
            T = inv.reshape(-1)[I].reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
            m.GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(P[first].astype(np.float32)))
            m.GetFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(T.reshape(-1).astype(np.int32)))
            m.GetFaceVertexCountsAttr().Set(Vt.IntArray([3] * len(T)))
            for a in list(p.GetAttributes()):
                if a.GetName() == "normals" or a.GetName().startswith("primvars:"): p.RemoveProperty(a.GetName())
    return f

def starts():
    """(yaw, offset x, offset y, tilt, tilt direction); the same list for every variant"""
    if not RAND: return [(math.radians(30 * (i % 12)), 0.0009 * (i // 12), 0.0, 0.0, 0.0) for i in range(24)]
    g = np.random.default_rng(SEED); L = []
    for _ in range(RAND):
        yaw, od, td = g.uniform(0, 2 * math.pi, 3); o = g.uniform(0, 0.0015); L.append((yaw, o * math.cos(od), o * math.sin(od), math.radians(g.uniform(0, 15)), td))
    return [tuple(float(v) for v in x) for x in L]

def place(prim, t, yaw=0.0, s=1.0, rot=None):
    x = UsdGeom.Xformable(prim)
    for a in ("translate", "rotateXYZ", "orient", "scale"):
        if prim.HasAttribute("xformOp:" + a): prim.GetAttribute("xformOp:" + a).Block()
    x.ClearXformOpOrder(); D = UsdGeom.XformOp.PrecisionDouble
    x.AddTranslateOp(D, "place").Set(Gf.Vec3d(*t))
    x.AddOrientOp(D, "place").Set(rot if rot else Gf.Quatd(math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)))
    x.AddScaleOp(D, "place").Set(Gf.Vec3d(s, s, s))

files = {m: flat(bolt, f"bolt_{m}.usdc", bolt_edit(m)) for m in ("shipped", "welded", "none", "sdf")}; nutf = flat(nut, "nut.usdc")
for name, (mode, ns, gpu, *opt) in VARIANTS.items():
    opt = opt[0] if opt else {}
    st = Usd.Stage.CreateNew(os.path.join(out, name + ".usda")); UsdGeom.SetStageMetersPerUnit(st, 1); UsdGeom.SetStageUpAxis(st, "Z")
    UsdPhysics.SetStageKilogramsPerUnit(st, 1); st.SetDefaultPrim(UsdGeom.Xform.Define(st, "/World").GetPrim())
    sc = UsdPhysics.Scene.Define(st, "/physicsScene"); sc.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1)); sc.CreateGravityMagnitudeAttr(9.81)
    q = sc.GetPrim(); q.SetMetadata("apiSchemas", Sdf.TokenListOp.CreateExplicit(["PhysxSceneAPI", "MaterialBindingAPI"]))
    T = Sdf.ValueTypeNames
    for k, t, v in [("solverType", T.Token, "TGS"), ("enableGPUDynamics", T.Bool, gpu), ("broadphaseType", T.Token, "GPU" if gpu else "MBP"),
                    ("timeStepsPerSecond", T.UInt, 250), ("enableCCD", T.Bool, False), ("enableStabilization", T.Bool, False),
                    ("bounceThreshold", T.Float, 0.5), ("frictionOffsetThreshold", T.Float, 0.04), ("frictionCorrelationDistance", T.Float, 0.025),
                    ("minPositionIterationCount", T.UInt, 1), ("maxPositionIterationCount", T.UInt, 255), ("minVelocityIterationCount", T.UInt, 0),
                    ("maxVelocityIterationCount", T.UInt, 255), ("gpuCollisionStackSize", T.UInt, 100000000 if not RAND else 1500000000), ("gpuMaxRigidContactCount", T.UInt, 8388608),
                    ("gpuMaxRigidPatchCount", T.UInt, 163840)]:   # RoboDojo env/environment/base_env.py
        q.CreateAttribute("physxScene:" + k, t).Set(v)
    if "part" in opt: q.CreateAttribute("physxScene:gpuMaxNumPartitions", T.UInt).Set(opt["part"])
    mat = UsdShade.Material.Define(st, "/World/mat"); a = UsdPhysics.MaterialAPI.Apply(mat.GetPrim()); a.CreateStaticFrictionAttr(0.5); a.CreateDynamicFrictionAttr(0.5); a.CreateRestitutionAttr(0.0)
    UsdShade.MaterialBindingAPI(q).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")
    S = starts()
    for i, (yaw, ox, oy, tilt, td) in enumerate(S):
        W = 6 if not RAND else 20; bx, by = 0.15 * (i % W), 0.15 * (i // W)
        b = st.DefinePrim(f"/World/bolt_{i:02d}"); b.GetReferences().AddReference("./" + files[mode]); place(b, (bx, by, 0))
        n = st.DefinePrim(f"/World/nut_{i:02d}"); n.GetReferences().AddReference("./" + nutf)
        q1 = Gf.Quatd(math.cos(tilt / 2), math.sin(tilt / 2) * math.cos(td), math.sin(tilt / 2) * math.sin(td), 0) * Gf.Quatd(math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
        c = Gf.Rotation(q1).TransformDir(Gf.Vec3d(AXIS_X * ns, 0, NUT_BOTTOM * ns))   # centre of the hole at the nut's lower face
        lift = 0.0135 * math.sin(tilt) + GAP   # the lower face clears the whole bolt tip, so no start overlaps
        place(n, (bx + ox - c[0], by + oy - c[1], BOLT_TOP + lift - c[2]), 0, ns, q1)
        if "iters" in opt: n.CreateAttribute("physxRigidBody:solverPositionIterationCount", T.Int).Set(opt["iters"])
        if "margin" in opt:
            for c_ in (b.GetPath().AppendPath("collision/model"), n.GetPath().AppendPath("collision/collisions")):
                st.OverridePrim(c_).CreateAttribute("physxCollision:contactOffset", T.Float).Set(opt["margin"])
        UsdPhysics.MassAPI.Apply(n).CreateMassAttr(0.05)
        UsdShade.MaterialBindingAPI.Apply(n).Bind(mat, UsdShade.Tokens.strongerThanDescendants, "physics")
    st.GetRootLayer().customLayerData = {"nut_scale": ns, "bolt_top": BOLT_TOP, "nut_bottom": NUT_BOTTOM, "count": len(S)}
    st.Save(); print("wrote", name)
