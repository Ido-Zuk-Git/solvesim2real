"""Frame check of the identified Panda inertials: for every Panda link, the hand and the fingers, compare the
centre of mass given in the XML with the centroid of the body's own collision mesh (uniform density, computed
by MuJoCo with the explicit inertials stripped). A wrong frame (e.g. a missing 90 deg rotation of the hand)
shows up as a COM far from the mesh centroid; the identified COM of a real link differs from its uniform-
density centroid only by the uneven mass distribution (motors), i.e. by a few cm at most.

Usage (robosuite on PYTHONPATH):  $PY frame_check.py OUT.json
"""
import json
import sys
import xml.etree.ElementTree as ET

import mujoco
import numpy as np

from robosuite.models.grippers import PandaGripper
from robosuite.models.robots import Panda

BODIES = ["link1", "link2", "link3", "link4", "link5", "link6", "link7", "right_gripper", "leftfinger", "rightfinger"]


def compile_xml(xml):
    return mujoco.MjModel.from_xml_string(xml)


def stripped(model_obj):
    """XML of the model with every <inertial> removed and visual geoms given zero density, so MuJoCo computes
    each body's COM from its collision geoms only."""
    root = ET.fromstring(model_obj.get_xml())
    for parent in root.iter():
        for child in list(parent):
            if child.tag == "inertial":
                parent.remove(child)
    for g in root.iter("geom"):
        if g.get("contype") == "0" and g.get("conaffinity") == "0":
            g.set("density", "0")
            g.set("mass", "0") if g.get("mass") else None
    comp = root.find("compiler")
    if comp is None:
        comp = ET.SubElement(root, "compiler")
    comp.set("inertiafromgeom", "true")
    return ET.tostring(root, encoding="unicode")


def main(out):
    res = {}
    for obj in (Panda(), PandaGripper()):
        m_xml = compile_xml(obj.get_xml())
        m_geo = compile_xml(stripped(obj))
        for b in range(1, m_xml.nbody):
            name = m_xml.body(b).name
            short = name.split("_", 1)[1] if name.startswith(("robot0_", "gripper0_")) else name
            if short not in BODIES:
                continue
            bg = mujoco.mj_name2id(m_geo, mujoco.mjtObj.mjOBJ_BODY, name)
            com_xml = np.array(m_xml.body_ipos[b])
            com_geo = np.array(m_geo.body_ipos[bg])
            res[short] = dict(
                mass=float(m_xml.body_mass[b]),
                com_xml=com_xml.round(4).tolist(),
                com_mesh=com_geo.round(4).tolist(),
                dist_mm=float(np.linalg.norm(com_xml - com_geo) * 1000),
            )
            print(f"{short:14s} m={m_xml.body_mass[b]:.4f}  com xml {com_xml.round(3)}  mesh {com_geo.round(3)}  "
                  f"dist {res[short]['dist_mm']:.1f} mm")
    with open(out, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
