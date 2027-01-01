"""The door alone, no robot action: (1) the torque that opens it at a steady 10 deg/s, (2) let it go at rest from
several angles and see where it is 4 s later.  Uses the compiled model of a logged run; gravity is off (the hinge is vertical).
usage: door_alone.py OUT.json AS_IS_RUN CORRECTED_RUN DEMO.diff [DOOR]      (the hinge spring's table is read from DEMO.diff)"""
import json, re, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
out, runs, diff = sys.argv[1], sys.argv[2:4], open(sys.argv[4]).read()
tab = [json.loads(x) for x in re.findall(r"^\+\s+(\[[-0-9., ]+\]),$", diff, re.M)]
res = {}
for name, run, spring in zip(("as_is", "corrected"), runs, (None, tab)):
    L = rlr_log.Log(run); m = L.model(); m.opt.gravity[:] = 0
    j = L.names["joint"].index(L.meta["door_joints"][int((sys.argv + ["0"])[5])]); qa, dof = m.jnt_qposadr[j], m.jnt_dofadr[j]
    sgn = np.sign(m.jnt_range[j].sum()); b = m.jnt_bodyid[j]
    parts = [b]
    for x in range(b + 1, m.nbody):
        if m.body_parentid[x] in parts: parts.append(x)
    # keep only the door and the carcass solid: nothing else can touch the door
    keep = set(parts) | {int(m.body_parentid[b])}
    for g in range(m.ngeom):
        if int(m.geom_bodyid[g]) not in keep: m.geom_contype[g] = m.geom_conaffinity[g] = 0
    d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]
    def closing(a): return 0.0 if spring is None else float(np.interp(np.degrees(a), *spring))
    M = np.zeros((m.nv, m.nv)); mujoco.mj_forward(m, d); mujoco.mj_fullM(m, M, d.qM)
    I = float(M[dof, dof]); w = np.radians(10)
    # inverse dynamics: the torque that turns the door at a steady 10 deg/s (acceleration 0) through each angle
    bins = []
    for x in range(0, 60):
        d.qpos[qa] = sgn * np.radians(x); d.qvel[:] = 0; d.qvel[dof] = sgn * w; d.qacc[:] = 0; d.qfrc_applied[:] = 0
        mujoco.mj_inverse(m, d); bins.append([x, round(float(sgn * d.qfrc_inverse[dof]) + closing(np.radians(x)), 3)])
    rel = []
    for deg in (5, 10, 15, 20, 22, 25, 30, 35, 45):
        d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]; d.qpos[qa] = sgn * np.radians(deg); shut = None
        for k in range(2000):
            a = sgn * d.qpos[qa]; d.qfrc_applied[dof] = -sgn * closing(a); mujoco.mj_step(m, d)
            if shut is None and np.degrees(sgn * d.qpos[qa]) < 1: shut = round((k + 1) * m.opt.timestep, 3)
        rel.append({"released_deg": deg, "after_4s_deg": round(float(np.degrees(sgn * d.qpos[qa])), 2), "shut_after_s": shut})
    res[name] = {"door_mass_kg": round(float(m.body_mass[parts].sum()), 4), "inertia_kgm2": round(I, 5), "damping": float(m.dof_damping[dof]),
                 "frictionloss": float(m.dof_frictionloss[dof]), "stiffness": float(m.jnt_stiffness[j]), "opening_torque_Nm": bins, "release": rel}
json.dump(res, open(out, "w"), indent=1)
for k, v in res.items():
    print(k, {x: v[x] for x in v if x not in ("opening_torque_Nm", "release")}); print("  torque", [(x, round(t, 2)) for x, t in v["opening_torque_Nm"][::4]]); print("  release", [(r["released_deg"], r["after_4s_deg"], r["shut_after_s"]) for r in v["release"]])
