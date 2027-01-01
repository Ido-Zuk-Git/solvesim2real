"""The gripper alone, no arm, no controller, no gravity: it closes on a round bar fixed in space, at several depths.
usage: hand_alone.py OUT.json AS_IS_RUN CORRECTED_RUN     (run directories: their run.json names the patched simulator)
Also the hand's geometry: palm, mount, pad and the inner surface of the finger, from the compiled gripper."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

TIP = 53.9  # mm, end of the finger from its mount


def gripper(run, bar=None):
    f = Path(json.loads((Path(run) / "run.json").read_text())["export"]) / "robosuite/models/assets/grippers/panda_gripper.xml"
    root = ET.parse(f).getroot()
    for m in root.iter("mesh"):
        if m.get("file"):
            m.set("file", str(f.parent / m.get("file")))
    ET.SubElement(root, "option", timestep="0.002", cone="elliptic", impratio="20", gravity="0 0 0")
    c = ET.SubElement(root, "contact")  # on the arm, hand and fingers are parent and child, which MuJoCo exempts from contact
    for b in ("leftfinger", "rightfinger", "finger_joint1_tip", "finger_joint2_tip"):
        ET.SubElement(c, "exclude", body1="right_gripper", body2=b)
    if bar:
        r, z = bar  # bar along the finger's width (world x), centre at height z above the flange; r: radius, or (half width, half depth)
        shape = dict(type="box", size="0.1 %f %f" % r) if isinstance(r, tuple) else dict(type="cylinder", size="%f 0.1" % r, quat="0.70710678 0 0.70710678 0")
        ET.SubElement(root.find("worldbody"), "geom", name="bar", pos="0 0 %f" % z, friction="1 0.005 0.0001", **shape)
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def width_axis(m, d):
    return d.xaxis[m.joint("finger_joint1").id]


def close(run, r, u):
    """opening (mm) after closing for 1.5 s on a bar of radius r whose centre is u mm from the finger's end; None: no room"""
    m0 = gripper(run)
    mount = 1e3 * m0.body("leftfinger").pos[2]
    z = mount + TIP - u
    if z - 1e3 * (r[1] if isinstance(r, tuple) else r) < 66.0:  # the palm's surface is 66 mm from the flange
        return None
    m = gripper(run, (r, z / 1e3))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    assert abs(width_axis(m, d)[0]) < 1e-6  # the bar lies across the closing direction
    d.qpos[:] = [0.04, -0.04]
    d.ctrl[:] = [0.04, -0.04]
    mujoco.mj_forward(m, d)
    d.ctrl[:] = 0
    for _ in range(750):
        mujoco.mj_step(m, d)
    n = sum(abs(force(m, d, i)) for i in range(d.ncon))
    return dict(opening_mm=round(1e3 * float(d.qpos[0] - d.qpos[1]), 2), sum_normal_N=round(float(n), 1))


def force(m, d, i):
    f = np.zeros(6)
    mujoco.mj_contactForce(m, d, i, f)
    return f[0]


def inner(run, xs=(1.0, 4.0, 7.5), zs=np.arange(1, 54, 1.0)):
    """distance (mm) from the grip plane to the finger's collision shape, by rays along the closing direction"""
    m = gripper(run)
    d = mujoco.MjData(m)
    d.qpos[:] = [0.01, -0.01]  # 10 mm each, so that the fingers do not hide each other
    mujoco.mj_forward(m, d)
    b, ax = m.body("leftfinger").id, width_axis(m, d)
    grp = np.array([1, 0, 0, 0, 0, 0], np.uint8)
    out = {}
    for x in xs:
        row = []
        for z in zs:
            p = d.xpos[b] + d.xmat[b].reshape(3, 3) @ np.array([x, 0, z]) / 1e3 - 0.005 * ax
            g = np.array([-1], np.int32)
            s = mujoco.mj_ray(m, d, p, ax, grp, 1, m.body("right_gripper").id, g)
            row.append(None if s < 0 else round(1e3 * s - 5.0, 2))
        out["x=%g" % x] = row
    return dict(z_mm=[float(z) for z in zs], inner_mm=out)


def main(out, runs):
    res = {}
    for name, run in runs.items():
        m = gripper(run)
        d = mujoco.MjData(m)
        mujoco.mj_forward(m, d)
        mount = 1e3 * float(m.body("leftfinger").pos[2])
        pads = [g for g in range(m.ngeom) if (m.geom(g).name or "").startswith("finger1_pad")]
        z = []
        for g in pads:
            R, p = d.geom_xmat[g].reshape(3, 3), d.geom_xpos[g]
            if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                i = m.geom_dataid[g]
                v = m.mesh_vert[m.mesh_vertadr[i] : m.mesh_vertadr[i] + m.mesh_vertnum[i]].astype(float)
            else:
                v = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) * m.geom_size[g]
            z += list(1e3 * (p[2] + np.einsum("ij,j->i", v, R[2])))
        h = m.geom("hand_collision").id
        i = m.geom_dataid[h]
        v = m.mesh_vert[m.mesh_vertadr[i] : m.mesh_vertadr[i] + m.mesh_vertnum[i]].astype(float)
        palm = 1e3 * (d.geom_xpos[h][2] + np.einsum("ij,j->i", v, d.geom_xmat[h].reshape(3, 3)[2]).max())
        res[name] = dict(mount_mm=mount, palm_mm=round(float(palm), 1), pad_from_flange_mm=[round(float(min(z)), 1), round(float(max(z)), 1)],
                         pad_from_mount_mm=[round(float(min(z)) - mount, 1), round(float(max(z)) - mount, 1)],
                         palm_to_pad_mm=round(float(min(z) - palm), 1), palm_to_tip_mm=round(float(mount + TIP - palm), 1),
                         tcp_mm=1e3 * float(m.body("eef").pos[2]), finger=inner(run))
        res[name]["bar"] = {"%.1f" % (1e3 * r): {"%g" % u: close(run, r, u) for u in range(4, 40, 2)} for r in (0.0059, 0.0124)}
        res[name]["bar"]["11.7x7.7"] = {"%g" % u: close(run, (0.0117, 0.0077), u) for u in range(4, 40, 2)}  # the handle of target seed 18
    Path(out).write_text(json.dumps(res, indent=1))
    for name, a in res.items():
        print(name, {k: v for k, v in a.items() if k not in ("finger", "bar")})
        for r, t in a["bar"].items():
            print("  bar r", r, {u: (v or {}).get("opening_mm") for u, v in t.items()})
        print("  inner x=4", dict(list(zip(a["finger"]["z_mm"], a["finger"]["inner_mm"]["x=4"]))[::4]))


if __name__ == "__main__":
    main(sys.argv[1], {"as_is": sys.argv[2], "corrected": sys.argv[3]})
