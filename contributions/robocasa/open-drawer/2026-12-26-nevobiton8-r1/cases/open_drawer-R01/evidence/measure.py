"""measure.py RUN_DIR OUT.json: what the hand does to the drawer, from the state log, every 0.02 s (every 10th physics step).

pull     force of the hand on the drawer (handle and front) along the opening direction, N
normal1/2, tangent1/2   normal force and friction force of finger 1 / 2 on the handle, N; use = friction / (coefficient x normal), largest contact value
opening  of the drawer (mm), speed (mm/s); f1, f2: how far each finger is open (mm); slip = hand position minus handle position along the pull (mm)
damper   damping x speed, N; closing: force of the closing spring (qfrc from the balance of the drawer)"""
import json, sys
import numpy as np
sys.path.insert(0, "sim/tools"); import log
L = log.Log(sys.argv[1]); a, D = L.a, L.desc["drawer"]; m = L.model(); g = L.names["geom"]; kb = L.names["key_body"]
q = L.qpos(D + "_slidejoint"); dof = L.desc["dof_adr"][L.names["joint"].index(D + "_slidejoint")]
o, v = -a["qpos"][:, q], -a["qvel"][:, dof]
f1, f2 = a["qpos"][:, L.qpos("gripper0_right_finger_joint1")], -a["qpos"][:, L.qpos("gripper0_right_finger_joint2")]
hand, handle = a["body_xpos"][:, kb.index("gripper0_right_eef")], a["body_xpos"][:, next(i for i, n in enumerate(kb) if "handle" in n)]
w_, x_, y_, z_ = a["body_xquat"][0, kb.index(D + "_inner_box")]; d = -np.array([2 * (x_ * y_ - w_ * z_), 1 - 2 * (x_ * x_ + z_ * z_), 2 * (y_ * z_ + w_ * x_)])   # opening direction: minus the slide axis (local y)
jid = L.names["joint"].index(D + "_slidejoint")
body = L.desc["geom_body"]; B = L.names["body"]; owner = [B[b] for b in body]
rows, STEP = [], int(sys.argv[6]) if len(sys.argv) > 6 else 10   # physics steps per row
for t in range(0, len(o) - 1, STEP):
    r = dict(t=round(float(a["time"][t] - a["time"][0]), 3), opening=o[t] * 1e3, speed=v[t] * 1e3, f1=f1[t] * 1e3, f2=f2[t] * 1e3, slip=float((hand[t] - handle[t]) @ d) * 1e3,
             pull=0., normal1=0., normal2=0., tangent1=0., tangent2=0., use1=0., use2=0., damper=float(m.dof_damping[dof]) * v[t])
    s = L.contacts(t)
    for (x, y), F, fr, mu in zip(a["contact_geom"][s], a["contact_force"][s], a["contact_frame"][s], a["contact_friction"][s]):
        rob = [("gripper0" in owner[i] or "robot0" in owner[i]) for i in (x, y)]; drw = [owner[i].startswith(D) for i in (x, y)]
        if not ((rob[0] and drw[1]) or (rob[1] and drw[0])): continue
        w = np.array(fr).reshape(3, 3).T @ F[:3] * (1 if drw[1] else -1)
        r["pull"] += float(w @ d)
        n = owner[x if rob[0] else y]; k = "1" if "leftfinger" in n or "finger1" in g[x if rob[0] else y] else "2" if "rightfinger" in n or "finger2" in g[x if rob[0] else y] else None
        if k:
            T = float(np.hypot(F[1], F[2])); r["normal" + k] += float(F[0]); r["tangent" + k] += T
            if F[0] > .5: r["use" + k] = max(r["use" + k], T / (mu[0] * F[0]))
    rows.append({k: round(float(x), 3) for k, x in r.items()})
P = [r for r in rows if r["opening"] > 1 and r["speed"] > 5 and r["pull"] > .1]
out = dict(run=sys.argv[1], drawer=D, damping=float(m.dof_damping[dof]), frictionloss=float(m.dof_frictionloss[dof]), stiffness=float(m.jnt_stiffness[jid]),
           moving_mass=float(m.body_subtreemass[m.jnt_bodyid[jid]]), handle_geoms=sorted({g[i] for i in range(len(g)) if "handle" in g[i]})[:4], rows=rows,
           max_opening_mm=float(o.max() * 1e3), peak_pull=max((r["pull"] for r in rows), default=0), n_moving=len(P),
           median_pull_moving=float(np.median([r["pull"] for r in P])) if P else None, median_speed_moving=float(np.median([r["speed"] for r in P])) if P else None)
json.dump(out, open(sys.argv[2], "w"), indent=0)
print({k: x for k, x in out.items() if k != "rows"})
if len(sys.argv) > 3:
    lo, hi, st = map(float, sys.argv[3:6])
    for r in rows:
        if lo <= r["t"] <= hi and abs((r["t"] - lo) / st - round((r["t"] - lo) / st)) < .05 * .02 / st + 1e-6: print(r)
