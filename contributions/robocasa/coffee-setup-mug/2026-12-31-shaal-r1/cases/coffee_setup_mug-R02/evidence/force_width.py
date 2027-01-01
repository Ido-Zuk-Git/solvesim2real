"""force_width.py RUN_DIR OUT.json [NAME=GRIPPER.xml ...]: squeeze against object width, without scene or controller.
For each gripper model: the hand alone (no gravity, fixed in space) is told to close on a rigid box of a given width, 3 s; the
normal force on each side of the box is read from its contacts. The pinned simulator's own panda_gripper.xml is taken from the
export of RUN_DIR/run.json."""
import json, os, sys
import xml.etree.ElementTree as ET
import mujoco, numpy as np

files = {"as is": json.load(open(sys.argv[1] + "/run.json"))["export"] + "/robosuite/models/assets/grippers/panda_gripper.xml"}
files.update(a.split("=", 1) for a in sys.argv[3:]); res = {}
for name, f in files.items():
    f = os.path.abspath(f); root = ET.parse(f).getroot(); mesh_dir = os.path.dirname(files["as is"])
    for e in root.iter("mesh"):
        if e.get("file"): e.set("file", os.path.join(mesh_dir, e.get("file")))
    ET.SubElement(root, "option", gravity="0 0 0", timestep="0.002", cone="elliptic", impratio="20")
    ex = ET.SubElement(root, "contact")  # on the robot the palm is the fingers' parent, so they do not collide; here it is fixed to the world
    for k in ("leftfinger", "rightfinger"): ET.SubElement(ex, "exclude", body1="right_gripper", body2=k)
    rows = []
    for w in (2, 5, 10, 12, 20, 30, 40, 50, 60, 70):
        r = ET.fromstring(ET.tostring(root)); wb = r.find("worldbody"); m0 = mujoco.MjModel.from_xml_string(ET.tostring(r, encoding="unicode")); d0 = mujoco.MjData(m0)
        mujoco.mj_forward(m0, d0); p = [d0.geom_xpos[m0.geom(f"finger{k}_pad_collision").id] for k in (1, 2)]; c = (p[0] + p[1]) / 2; ax = np.abs(p[0] - p[1]).argmax()
        size = [0.006] * 3; size[ax] = w / 2000
        ET.SubElement(wb, "geom", name="box", type="box", pos=" ".join(map(str, c)), size=" ".join(map(str, size)))
        m = mujoco.MjModel.from_xml_string(ET.tostring(r, encoding="unicode")); d = mujoco.MjData(m); b = m.geom("box").id
        for j, v in (("finger_joint1", 0.04), ("finger_joint2", -0.04)): d.qpos[m.jnt_qposadr[m.joint(j).id]] = v
        d.ctrl[:] = 0  # closed
        for _ in range(1500): mujoco.mj_step(m, d)
        mujoco.mj_forward(m, d); N = {1: 0.0, 2: 0.0}; fc = np.zeros(6)
        for k in range(d.ncon):
            g = [d.contact[k].geom1, d.contact[k].geom2]
            if b in g:
                mujoco.mj_contactForce(m, d, k, fc); n = m.geom(g[0] if g[1] == b else g[1]).name; N[1 if "finger1" in n else 2] += float(fc[0])
        rows.append(dict(width_mm=w, finger1_N=round(N[1], 2), finger2_N=round(N[2], 2)))
    res[name] = rows; print(name, [(x["width_mm"], x["finger1_N"], x["finger2_N"]) for x in rows])
json.dump(res, open(sys.argv[2], "w"), indent=1)
