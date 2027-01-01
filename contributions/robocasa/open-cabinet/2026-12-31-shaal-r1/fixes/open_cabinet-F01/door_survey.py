"""Every hinged cabinet door of a set of kitchens: (1) what it touches when shut and up to 60 degrees; (2) no robot action: released at
rest from several angles, where it is 4 s later; (3) the torque that opens it at a steady 10 deg/s (own cabinet only).
usage: door_survey.py OUT.json LAYOUT[,LAYOUT...]     (trees by PYTHONPATH)"""
import json, sys
import mujoco, numpy as np, robosuite, robocasa
from robocasa.models.fixtures.cabinets import SingleCabinet, HingeCabinet
REL = (5, 10, 15, 20, 30, 45, 70)
rows = []
for L in [int(x) for x in sys.argv[2].split(",")]:
    env = robosuite.make("Kitchen", robots="PandaOmron", layout_ids=L, style_ids=L, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
    env.reset(); m, d = env.sim.model._model, env.sim.data._data
    q0 = d.qpos.copy(); name = lambda t, i: mujoco.mj_id2name(m, t, i) or ""
    doors = []
    for f in env.fixtures.values():
        if isinstance(f, (SingleCabinet, HingeCabinet)):
            for jn in f.door_joint_names:
                j = env.sim.model.joint_name2id(jn); b = int(m.jnt_bodyid[j]); parts = [b]
                for x in range(b + 1, m.nbody):
                    if m.body_parentid[x] in parts: parts.append(x)
                doors.append(dict(layout=L, joint=jn, cab=type(f).__name__, j=j, parts=parts, own=int(m.body_parentid[b]), sgn=float(np.sign(m.jnt_range[j].sum())), touches={}, w=float(f.size[0]), h=float(f.size[2])))
    # 1: sweep each door alone, all others shut
    for D in doors:
        P = set(D["parts"])
        for deg in (0, 0.5, 1, 2, 3, 5, 8, 12, 17, 25, 35, 45, 60):
            d.qpos[:] = q0; d.qvel[:] = 0; d.qpos[m.jnt_qposadr[D["j"]]] = D["sgn"] * np.radians(deg); mujoco.mj_fwdPosition(m, d)
            for c in range(d.ncon):
                b1, b2 = (int(m.geom_bodyid[g]) for g in d.contact.geom[c])
                if (b1 in P) == (b2 in P): continue
                o = b2 if b1 in P else b1; k = name(1, o)
                D["touches"].setdefault(k, []).append([deg, round(float(d.contact.dist[c]) * 1e3, 2)])
        D["touches"] = {("OWN" if k == name(1, D["own"]) else k): [min(x[1] for x in v), sorted({x[0] for x in v})] for k, v in D["touches"].items()}
        d.qpos[:] = q0; d.qvel[:] = 0; a = D["sgn"] * np.radians(20); dof = m.jnt_dofadr[D["j"]]; tq = []
        for deg in (4, 10, 20, 35, 60):
            d.qpos[:] = q0; d.qpos[m.jnt_qposadr[D["j"]]] = D["sgn"] * np.radians(deg); d.qvel[:] = 0; d.qvel[dof] = D["sgn"] * np.radians(10); d.qacc[:] = 0; d.ctrl[:] = 0
            mujoco.mj_inverse(m, d); mujoco.mj_fwdActuation(m, d); tq.append(round(float(D["sgn"] * (d.qfrc_inverse[dof] - d.qfrc_actuator[dof])), 3))
        D["open_torque"] = tq
    # 2: all doors released together
    for deg in REL:
        d.qpos[:] = q0; d.qvel[:] = 0; d.ctrl[:] = 0; d.qacc_warmstart[:] = 0; d.time = 0
        # one door per cabinet pair is enough to collide: open all; doors that touch each other when open are reported above
        for D in doors: d.qpos[m.jnt_qposadr[D["j"]]] = D["sgn"] * np.radians(deg)
        mujoco.mj_step(m, d, 2000)
        for D in doors: D.setdefault("after", []).append(round(float(np.degrees(D["sgn"] * d.qpos[m.jnt_qposadr[D["j"]]])), 2))
    rows += [{k: v for k, v in D.items() if k not in ("parts",)} for D in doors]
    env.close()
json.dump(rows, open(sys.argv[1], "w"))
print(len(rows), "doors", flush=True)
