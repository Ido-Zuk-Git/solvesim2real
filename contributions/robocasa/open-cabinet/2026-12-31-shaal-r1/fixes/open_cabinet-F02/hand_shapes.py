"""The gripper alone with each finger shape: opening on a fixed bar at several depths, and the force that pulls a gripped round bar out.
usage: hand_shapes.py CASE_EVIDENCE_DIR OUT.json NAME=RUNDIR ...   (run.json of RUNDIR names the export)"""
import json, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, sys.argv[1]); import hand_alone as H, mujoco, numpy as np
def pull(run, r, u, mu=None):
    """bar on a slide along the fingers, gripped for 1.5 s, then pulled out with a slowly growing force: the force (N) at which it has moved 2 mm"""
    f0 = H.gripper(run); z = 1e3 * f0.body("leftfinger").pos[2] + H.TIP - u
    f = H.Path(json.loads((H.Path(run) / "run.json").read_text())["export"]) / "robosuite/models/assets/grippers/panda_gripper.xml"
    root = ET.parse(f).getroot()
    for m in root.iter("mesh"):
        if m.get("file"): m.set("file", str(f.parent / m.get("file")))
    ET.SubElement(root, "option", timestep="0.002", cone="elliptic", impratio="20", gravity="0 0 0"); c = ET.SubElement(root, "contact")
    for b in ("leftfinger", "rightfinger", "finger_joint1_tip", "finger_joint2_tip"): ET.SubElement(c, "exclude", body1="right_gripper", body2=b)
    if mu is not None:
        for g in root.iter("geom"):
            if "pad" in g.get("name", ""): g.set("friction", "%g 0.005 0.0001" % mu); g.set("priority", "1")
    b = ET.SubElement(root.find("worldbody"), "body", name="bar", pos="0 0 %f" % (z / 1e3)); ET.SubElement(b, "joint", name="out", type="slide", axis="0 0 1", damping="20")
    ET.SubElement(b, "geom", type="cylinder", size="%f 0.1" % (r / 1e3), quat="0.70710678 0 0.70710678 0", mass="0.3", friction="1 0.005 0.0001")
    m = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode")); d = mujoco.MjData(m); q = m.joint("out").qposadr[0]; v = m.joint("out").dofadr[0]
    fing = [m.joint("finger_joint%d" % i).qposadr[0] for i in (1, 2)]; d.qpos[fing] = [0.04, -0.04]; d.ctrl[:] = 0
    for _ in range(750): mujoco.mj_step(m, d)
    q0, op = d.qpos[q], 1e3 * (d.qpos[fing[0]] - d.qpos[fing[1]])
    for k in range(20000):
        d.qfrc_applied[v] = 0.01 * k; mujoco.mj_step(m, d)
        if d.qpos[q] - q0 > 0.002: break
    return dict(opening_mm=round(float(op), 2), pull_N=round(0.01 * k, 1))
res = {}
for a in sys.argv[3:]:
    n, run = a.split("=")
    res[n] = dict(inner_mm={"z%d" % z: v for z, v in zip(range(1, 54), H.inner(run)["inner_mm"]["x=4"]) if z % 3 == 0},
        bar={k: {"%d" % u: (H.close(run, s, u) or {}).get("opening_mm") for u in range(4, 34, 2)} for k, s in (("r5.9", .0059), ("r12.4", .0124), ("handle 11.7x7.7", (.0117, .0077)))},
        pull={"mu%s r%g u%g" % (mu, r, u): pull(run, r, u, mu) for mu in (None, 0.85) for r, u in ((5.9, 9), (5.9, 14), (12.4, 9))})
json.dump(res, open(sys.argv[2], "w"), indent=1)
for n, x in res.items(): print(n, json.dumps(x))
