"""The case's door_alone.py for models whose closing spring is in the model itself: opening torque at a steady 10 deg/s; release at rest.
usage: door_alone_fix.py OUT.json AS_IS_RUN FIXED_RUN [DOOR]      (logged runs)"""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
res = {}
for lab, run in zip(("as_is", "fixed"), sys.argv[2:4]):
    L = rlr_log.Log(run); m = L.model(); m.opt.gravity[:] = 0
    j = L.names["joint"].index(L.meta["door_joints"][int((sys.argv + ["1"])[4])]); qa, dof = m.jnt_qposadr[j], m.jnt_dofadr[j]; s = np.sign(m.jnt_range[j].sum()); b = m.jnt_bodyid[j]; parts = [b]
    for x in range(b + 1, m.nbody):
        if m.body_parentid[x] in parts: parts.append(x)
    keep = set(parts) | {int(m.body_parentid[b])}
    for g in range(m.ngeom):
        if int(m.geom_bodyid[g]) not in keep: m.geom_contype[g] = m.geom_conaffinity[g] = 0
    d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]; tq = {}
    for x in (2, 4, 8, 12, 16, 20, 25, 30, 45, 60):
        d.qpos[qa] = s * np.radians(x); d.qvel[:] = 0; d.qvel[dof] = s * np.radians(10); d.qacc[:] = 0
        mujoco.mj_inverse(m, d); mujoco.mj_fwdActuation(m, d); tq[x] = round(float(s * (d.qfrc_inverse[dof] - d.qfrc_actuator[dof])), 2)
    rel = []
    for x in (5, 10, 15, 20, 22, 25, 30, 45, 70):
        d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]; d.qpos[qa] = s * np.radians(x); shut, top, back = None, 0.0, 0.0
        for k in range(2000):
            mujoco.mj_step(m, d); a = np.degrees(s * d.qpos[qa]); top = max(top, -np.degrees(s * d.qvel[dof]))
            if shut is None and a < 1: shut = round((k + 1) * m.opt.timestep, 3)
            elif shut: back = max(back, a)
        rel.append(dict(released=x, after_4s=round(float(a), 2), shut_after_s=shut, top_speed_deg_s=round(float(top), 1), rebound_deg=round(float(back), 2) if shut else None))
    res[lab] = dict(mass=round(float(m.body_mass[parts].sum()), 3), damping=float(m.dof_damping[dof]), frictionloss=float(m.dof_frictionloss[dof]), opening_torque=tq, release=rel)
    print(lab, res[lab]["mass"], tq); [print("   ", r) for r in rel]
json.dump(res, open(sys.argv[1], "w"), indent=1)
