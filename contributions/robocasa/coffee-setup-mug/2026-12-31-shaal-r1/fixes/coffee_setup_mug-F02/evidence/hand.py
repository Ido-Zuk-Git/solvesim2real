"""hand.py OUT.json [GRIPPER ...]: what a two-finger gripper does on its own (no arm, no gravity), for the robosuite on PYTHONPATH.
The gripper model is fixed in space and driven as robosuite drives it (format_action at 20 Hz, action scaled to the control range, 2 ms).
Per gripper: free closing and opening speed of finger 1; then, for boxes of several widths held between the pads: the normal force on each
side after 2 s, the deepest contact, the time from the open command to the first motion and to the loss of contact; and the sideways drift of
the held box in 2 s when it is pushed along the closing direction with 3.5 N (the weight of the case's mug) and with 1 N."""
import copy, json, sys
import xml.etree.ElementTree as ET
import mujoco, numpy as np, robosuite
from robosuite.models.grippers import GRIPPER_MAPPING
from robosuite.models.world import MujocoWorldBase

names = sys.argv[2:] or ["PandaGripper", "RethinkGripper", "Robotiq85Gripper", "Robotiq140Gripper", "XArm7Gripper"]
WIDTHS = (2, 4, 6, 8, 10, 12, 20, 30, 40, 50, 60, 70)


def build(name, width=None, axis=None, centre=None):
    g = GRIPPER_MAPPING[name](); w = MujocoWorldBase(); w.merge(g)
    if width:
        size = np.full(3, 0.006); size[axis] = width / 2000
        b = ET.SubElement(w.worldbody, "body", name="box", pos=" ".join(map(str, centre)))
        ET.SubElement(b, "freejoint"); ET.SubElement(b, "geom", name="box", type="box", size=" ".join(map(str, size)), mass="0.35", friction="1 0.005 0.0001")
    xml = w.get_xml(); m = mujoco.MjModel.from_xml_string(xml); m.opt.gravity[:] = 0; d = mujoco.MjData(m)
    # on a robot the palm and the fingers are parent and child; a palm fixed to the world would push the fingers away
    for i in range(m.ngeom):
        n = m.geom(i).name
        if m.geom_bodyid[i] and m.body_weldid[m.geom_bodyid[i]] == 0: m.geom_contype[i] = m.geom_conaffinity[i] = 0
    return g, m, d


def drive(g, m, d, cmd, seconds, rec=None):
    """the same mapping as SimpleGripController"""
    ids = [m.actuator(a).id for a in g.actuators]; r = m.actuator_ctrlrange[ids]
    for k in range(int(round(seconds / 0.002))):
        if k % 25 == 0: a = np.array(g.format_action(np.array([cmd])))
        d.ctrl[ids] = r.mean(1) + 0.5 * (r[:, 1] - r[:, 0]) * a
        mujoco.mj_step(m, d)
        if rec is not None: rec.append(probe(g, m, d))


def pads(g, m):
    ig = g.important_geoms; return [[m.geom(x).id for k, v in ig.items() if k.startswith(s) for x in v] for s in ("left", "right")]


def probe(g, m, d):
    N = [0.0, 0.0]; deep = 0.0; b = m.geom("box").id if BOX else -1; fc = np.zeros(6)
    for c in range(d.ncon):
        p = d.contact[c].geom
        if b in p:
            o = p[0] if p[1] == b else p[1]; mujoco.mj_contactForce(m, d, c, fc); deep = min(deep, d.contact[c].dist)
            for s in (0, 1):
                if o in PADS[s]: N[s] += fc[0]
    j = m.actuator_trnid[m.actuator(g.actuators[0]).id, 0]
    jid = j if m.actuator_trntype[m.actuator(g.actuators[0]).id] == 0 else 0
    return [d.time, N[0], N[1], deep, d.qpos[m.jnt_qposadr[jid]], d.qvel[m.jnt_dofadr[jid]], *(d.body("box").xpos if BOX else (0, 0, 0))]


res = {"robosuite": robosuite.__file__}
for name in names:
    BOX = False; g, m, d = build(name); PADS = pads(g, m); out = {}
    drive(g, m, d, -1, 1.5); pl, pr = (np.mean([d.geom_xpos[m.geom(x).id] for x in g.important_geoms[k]], 0) for k in ("left_fingerpad", "right_fingerpad"))
    centre = (pl + pr) / 2; axis = int(np.abs(pl - pr).argmax())
    rec = []; drive(g, m, d, 1, 1.5, rec); A = np.array(rec); rec = []; drive(g, m, d, -1, 1.5, rec); B = np.array(rec)
    unit = 1e3; out["closing_speed_max"] = round(unit * np.abs(A[:, 5]).max(), 1); out["opening_speed_max"] = round(unit * np.abs(B[:, 5]).max(), 1)
    out["unit"] = "mm/s for a slide joint, mrad/s for a hinge"
    def t10_90(X): q = np.abs(X[:, 4] - X[0, 4]) / np.ptp(X[:, 4]); return round(float(X[np.argmax(q > .9), 0] - X[0, 0]), 3)
    out["closing_90pct_s"], out["opening_90pct_s"] = t10_90(A), t10_90(B)
    rows = []
    for w in WIDTHS:
        if w / 1000 > np.abs(pl - pr)[axis] - 0.008 + 0.004: continue
        BOX = True; g, m, d = build(name, w, axis, centre); PADS = pads(g, m)
        q0 = d.qpos.copy(); box = d.body("box"); adr = m.jnt_qposadr[m.body_jntadr[box.id]]
        hold = d.qpos[adr:adr + 7].copy()
        for _ in range(30): drive(g, m, d, -1, 0.05); d.qpos[adr:adr + 7] = hold; d.qvel[m.jnt_dofadr[m.body_jntadr[box.id]]:][:6] = 0
        rec = []; drive(g, m, d, 1, 2.0, rec); H = np.array(rec); r = dict(width_mm=w, N1=round(H[-50:, 1].mean(), 2), N2=round(H[-50:, 2].mean(), 2), deepest_mm=round(-1e3 * H[-50:, 3].min(), 3), impact_N=round(H[:, 1:3].max(), 1))
        full = copy.copy(d); act = np.array(g.current_action)
        for f in (1.0, 3.5):
            d2 = copy.copy(full); g.current_action = act.copy(); d2.xfrc_applied[box.id, axis] = f; rec = []
            p0 = d2.body("box").xpos[axis]; drive(g, m, d2, 1, 2.0, rec); R = np.array(rec); r[f"drift_mm_2s_{f}N"] = round(1e3 * (d2.body("box").xpos[axis] - p0), 2)
            r[f"N_after_drift_{f}N"] = [round(v, 1) for v in R[-50:, 1:3].mean(0)]
        g.current_action = act.copy(); rec = []; drive(g, m, d, -1, 1.0, rec); O = np.array(rec); free = np.nonzero(O[:, 1] + O[:, 2] < 1e-9)[0]; mv = np.nonzero(np.abs(O[:, 4] - O[0, 4]) > (5e-4))[0]
        r["open_first_motion_s"] = round(O[mv[0], 0] - O[0, 0], 3) if len(mv) else None; r["open_contact_lost_s"] = round(O[free[0], 0] - O[0, 0], 3) if len(free) else None
        rows.append(r)
    out["boxes"] = rows; res[name] = out
json.dump(res, open(sys.argv[1], "w"), indent=1, default=float)
