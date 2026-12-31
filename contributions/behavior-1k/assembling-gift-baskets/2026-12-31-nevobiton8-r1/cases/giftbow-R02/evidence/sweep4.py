"""First 2.4 s (72 actions) of the Scout's episodes under many settings, all in one process. argv: outfile configs(comma, or all)"""
import sys, json, os, time, traceback
from pathlib import Path
WS = Path("<workspace>"); sys.path.insert(0, str(WS / "cases/giftbow"))
out = Path(sys.argv[1]); want = sys.argv[2]; sys.argv = sys.argv[:1]
import numpy as np, scene, world as W, torch as th
N = 72
_l = scene.load_ref
def short(s):
    r = _l(s); r["action"] = r["action"][:N]; return r
scene.load_ref = short
def main():
    og, env = W.load(); w = scene.World(og, env); rob = w.rob; st = og.sim.stage
    import omnigibson.lazy as lazy
    from pxr import UsdPhysics, UsdShade, PhysxSchema, Sdf
    fing = [l for s in "LR" for l in rob.finger_links[scene.NAME[s]]]
    links = fing + [l for o in w.items for l in o.links.values()]
    apis = [a for l in links for a in l._engine_collision_apis]
    fj = [st.GetPrimAtPath(rob.joints[n].prim_path) for s in "LR" for n in rob.finger_joint_names[scene.NAME[s]]]
    aj = [st.GetPrimAtPath(rob.joints[f"{scene.NAME[s]}_arm_joint{i}"].prim_path) for s in "LR" for i in range(1, 8)]
    mat = None
    def usd(f):
        og.sim.stop()
        with og.sim.editing_usd(): f()
    cprims = [a.GetPrim() for l in links for a in l._collision_apis]
    def offset(v): return lambda: [(PhysxSchema.PhysxCollisionAPI.Apply(p).CreateContactOffsetAttr().Set(v), PhysxSchema.PhysxCollisionAPI(p).CreateRestOffsetAttr().Set(0.0 if v > 0 else float("-inf"))) for p in cprims]
    def depen(v): return lambda: [PhysxSchema.PhysxRigidBodyAPI(l.prim).GetMaxDepenetrationVelocityAttr().Set(v) for l in links]
    def arma(js, v): return lambda: [PhysxSchema.PhysxJointAPI.Apply(j).CreateArmatureAttr().Set(v) for j in js]
    def material(mu, k, d):
        def f():
            m = UsdShade.Material.Define(st, "/World/pad_mat"); p = m.GetPrim()
            a = UsdPhysics.MaterialAPI.Apply(p); a.CreateStaticFrictionAttr().Set(mu); a.CreateDynamicFrictionAttr().Set(mu); a.CreateRestitutionAttr().Set(0.0)
            x = PhysxSchema.PhysxMaterialAPI.Apply(p); x.CreateCompliantContactStiffnessAttr().Set(k); x.CreateCompliantContactDampingAttr().Set(d)
            for l in fing:
                for g in l.collision_meshes.values():
                    UsdShade.MaterialBindingAPI.Apply(g.prim).Bind(m, UsdShade.Tokens.strongerThanDescendants, "physics")
        return f
    def unmat():
        for l in fing:
            for g in l.collision_meshes.values(): UsdShade.MaterialBindingAPI.Apply(g.prim).UnbindAllBindings()
    v = lambda: rob._articulation_view
    iarm = [i for s in "LR" for i in w.qarm[s]]; ifin = [i for s in "LR" for i in w.qfin[s]]
    def gains(kp, kd): return lambda: v().set_gains(kps=th.full((1, 14), float(kp)), kds=th.full((1, 14), float(kd)), joint_indices=th.tensor(iarm))
    def eff(f): return lambda: v().set_max_efforts(th.full((1, 4), float(f)), joint_indices=th.tensor(ifin))
    def jfr(f): return lambda: v().set_friction_coefficients(th.full((1, 4), float(f)), joint_indices=th.tensor(ifin))
    def its(what, k):
        for q in st.Traverse():
            for a in (f"physxArticulation:{what}", f"physxRigidBody:{what}"):
                at = q.GetAttribute(a)
                if at and at.Get() is not None: at.Set(k)
    def iters(k): return lambda: its("solverPositionIterationCount", k)
    def viters(k): return lambda: its("solverVelocityIterationCount", k)
    def fg(kp, kd): return lambda: v().set_gains(kps=th.full((1, 4), float(kp)), kds=th.full((1, 4), float(kd)), joint_indices=th.tensor(ifin))
    def vlim(x): return lambda: v().set_max_velocities(th.full((1, 4), float(x)), joint_indices=th.tensor(ifin))
    A = arma; z = lambda: None
    scn = next(p for p in st.Traverse() if p.IsA(UsdPhysics.Scene)); both = lambda *f: (lambda: [g() for g in f])
    def last(on):
        def f():
            scn.CreateAttribute("physxScene:solveArticulationContactLast", Sdf.ValueTypeNames.Bool).Set(on)
            print("scene", scn.GetPath(), "contact last", scn.GetAttribute("physxScene:solveArticulationContactLast").Get(), flush=True)
        return f
    C = {"asis": (z, z, z), "off1": (offset(.001), offset(float("-inf")), z), "off5": (offset(.005), offset(float("-inf")), z), "off20": (offset(.02), offset(float("-inf")), z),
         "dep03": (depen(.3), depen(3.), z), "dep100": (depen(100.), depen(3.), z),
         "arm001": (A(fj, .01), A(fj, 0.), z), "arm01": (A(fj, .1), A(fj, 0.), z), "arm1": (A(fj, 1.), A(fj, 0.), z), "armj01": (A(aj, .1), A(aj, 0.), z),
         "matdef": (material(.5, 0., 0.), unmat, z), "mu08": (material(.8, 0., 0.), unmat, z), "pad1e5": (material(.5, 1e5, 300.), unmat, z), "pad1e4": (material(.5, 1e4, 100.), unmat, z), "pad3e3": (material(.5, 3e3, 30.), unmat, z),
         "it8": (iters(8), iters(32), z), "it128": (iters(128), iters(32), z), "it255": (iters(255), iters(32), z), "vel4": (viters(4), viters(1), z),
         "fkp1e4": (z, z, fg(1e4, 1e2)), "fkp1e5": (z, z, fg(1e5, 1e3)), "fkp1e6": (z, z, fg(1e6, 1e4)), "fkd1e3": (z, z, fg(1e7, 1e3)), "allkp1e5": (z, z, lambda: (fg(1e5, 1e3)(), gains(1e5, 1e3)())),
         "refl225": (A(fj, 2.25), A(fj, 0.), z), "refl625": (A(fj, 6.25), A(fj, 0.), z), "refl9": (A(fj, 9.), A(fj, 0.), z),
         "nolim": (z, z, vlim(100.)), "f300": (z, z, eff(300)), "f100": (z, z, eff(100)), "f150": (z, z, eff(150)), "f110": (z, z, eff(110)), "read": (z, z, lambda: cur.update(lim=[np.asarray(v().get_max_efforts()).reshape(-1)[ifin].tolist(), np.asarray(v().get_max_velocities()).reshape(-1)[ifin].tolist()])),
         "clast": (last(True), last(False), z), "clast625": (both(last(True), A(fj, 6.25)), both(last(False), A(fj, 0.)), z), "clast50": (last(True), last(False), eff(50)), "clast150": (last(True), last(False), eff(150)), "clast_nolim": (last(True), last(False), vlim(100.)), "v05": (z, z, vlim(.5)), "v1": (z, z, vlim(1.)), "v05r": (A(fj, 6.25), A(fj, 0.), vlim(.5)), "refl625f150": (A(fj, 6.25), A(fj, 0.), eff(150)), "refl1": (A(fj, 1.), A(fj, 0.), z), "refl4": (A(fj, 4.), A(fj, 0.), z), "refl225f150": (A(fj, 2.25), A(fj, 0.), eff(150)), "gain1000": (z, z, gains(1000, 200)), "gain1e4": (z, z, gains(1e4, 1e3)), "f50": (z, z, eff(50)), "f200": (z, z, eff(200)), "f30": (z, z, eff(30)), "asis2": (z, z, z)}
    post = rob.post_step; cur = {}; rows = []
    def hook():
        if cur["new"]: cur["new"] = False; cur["rt"]()
        s = cur["side"]; arm = scene.NAME[s]; it = cur["item"]; q = rob.get_joint_positions().numpy()
        r = [*q[w.qfin[s]], *it.get_position_orientation()[0].numpy(), float(rob._ag_obj_in_hand[arm] is it), *rob.eef_links[arm].get_position_orientation()[0].numpy()]
        try:
            M = np.asarray(rob._rigid_contact_view.get_contact_force_matrix(dt=og.sim.get_physics_dt()))
            ri = rob._rigid_contact_view_row_path_to_idx[it.root_link.prim_path]
            for l in rob.finger_links[arm]: r.append(float(np.linalg.norm(M[ri, rob._rigid_contact_view_col_path_to_idx[l.prim_path]])))
        except Exception as e: cur["err"] = repr(e); r += [np.nan] * 2
        try:
            J = np.asarray(v()._physics_view.get_dof_projected_joint_forces()).reshape(-1); r += J[w.qfin[s]].tolist()
        except Exception as e: cur["err2"] = repr(e); r += [np.nan] * 2
        rows.append(r); post()
    rob.post_step = hook
    (out.parent / "finger_joint.json").write_text(json.dumps(dict(joint={str(k): str(x) for q in fj[:1] for k, x in ((b.GetName(), b.Get()) for b in q.GetAttributes())}, apis=[str(x) for x in fj[0].GetAppliedSchemas()], arm={b.GetName(): str(b.Get()) for b in aj[0].GetAttributes()}, colliders=len(cprims), with_engine_api=len(apis)), indent=1))
    names = list(C) if want == "all" else want.split(",")
    print("n colliders", len(cprims), "with engine api", len(apis), flush=True)
    for n in names:
        on, off, rt = C[n]; res = []
        try: usd(on)
        except Exception as e: print("FAILED", n, repr(e), flush=True); continue
        for s in range(12):
            sp = scene.SEEDS[str(s)]; rows.clear(); cur.update(side=sp["side"], item=w.obj(sp["item"]), new=True, rt=rt)
            try: r = scene.run(w, s)
            except Exception as e: res.append(dict(seed=s, err=repr(e))); continue
            x = np.array(rows); c = 120; e = x[-30:]
            d = np.linalg.norm(x[:, 2:5] - x[:, 6:9], axis=1)
            res.append(dict(seed=s, held=bool(x[-1, 5]), hash=r["state_hash"][:8], q=(x[-1, :2] * 1e3).round(1).tolist(), dist=[round(float(d[c - 1]) * 1e3), round(float(d[-1]) * 1e3)],
                peak=r["metrics"]["item_speed_at_closing_m_s"], trace=np.round(x[c-6:c+168,[0,1,9,10,11,12]],4).tolist(), F=np.median(x[c + 24:c + 40, 9:11], 0).round(1).tolist(), J=np.median(x[c + 24:c + 40, 11:13], 0).round(1).tolist()))
        try: usd(off)
        except Exception as e: print("OFF FAILED", n, repr(e), flush=True)
        with open(out, "a") as f: f.write(json.dumps(dict(config=n, lim=cur.get("lim"), err=cur.get("err"), err2=cur.get("err2"), res=res)) + "\n")
        print(n, "".join("1" if r.get("held") else "0" for r in res), flush=True)
try: main()
except BaseException: traceback.print_exc(); sys.stderr.flush(); os._exit(1)
os._exit(0)
