"""creep.py HAND_PY OUT.json: a box held by the Panda hand alone and pushed along the closing direction for 10 s: how far does it move? (the Reviewer's creep.py, with more widths; uses build, drive, pads and probe of hand.py)"""
import copy, json, sys
import numpy as np
src = open(sys.argv[1]).read().split("res = {")[0]; out = sys.argv[2]; sys.argv = ["hand.py", out, "PandaGripper"]; exec(src)
res = []
for w in (10, 20, 30, 40, 50, 60):
    for f in (1.0, 2.0, 3.5, 10.0):
        BOX = False; g, m, d = build("PandaGripper"); PADS = pads(g, m); drive(g, m, d, -1, 1.5)
        pl, pr = (np.mean([d.geom_xpos[m.geom(x).id] for x in g.important_geoms[k]], 0) for k in ("left_fingerpad", "right_fingerpad")); axis = int(np.abs(pl - pr).argmax()); centre = (pl + pr) / 2
        BOX = True; g, m, d = build("PandaGripper", w, axis, centre); PADS = pads(g, m); box = d.body("box"); a = m.jnt_qposadr[m.body_jntadr[box.id]]; hold = d.qpos[a:a + 7].copy()
        for _ in range(30): drive(g, m, d, -1, 0.05); d.qpos[a:a + 7] = hold; d.qvel[m.jnt_dofadr[m.body_jntadr[box.id]]:][:6] = 0
        drive(g, m, d, 1, 2.0); p0 = box.xpos[axis]; d.xfrc_applied[box.id, axis] = f; T = {}
        for t in range(1, 11):
            drive(g, m, d, 1, 1.0)
            if t in (2, 5, 10): T[t] = round(1e3 * (box.xpos[axis] - p0), 2)
        P = []; 
        BOXN = [round(x, 1) for x in probe(g, m, d)[1:3]]; res.append(dict(width=w, push=f, drift_mm=T, N_end=BOXN)); print(res[-1], flush=True)
json.dump(res, open(out, "w"))
