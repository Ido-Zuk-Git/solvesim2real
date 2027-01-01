"""inertia_tensor.py CAT:MODEL ...: full inertia tensor of an object (principal values with their axes) live and after a save and restore. py.sh TREE."""
import sys, tempfile, xml.etree.ElementTree as ET, numpy as np, mujoco
from robocasa.models.objects.kitchen_object_utils import OBJ_CATEGORIES
from robocasa.models.objects.objects import MJCFObject
def tensor(m, b): R = np.zeros(9); mujoco.mju_quat2Mat(R, m.body_iquat[b]); R = R.reshape(3, 3); return R @ np.diag(m.body_inertia[b]) @ R.T
for a in sys.argv[1:]:
    c, n = a.split(":"); oc, p = next((oc, p) for oc in OBJ_CATEGORIES[c].values() for p in oc.mjcf_paths if f"/{n}/" in p)
    o = MJCFObject(name="o", mjcf_path=p, **oc.get_mjcf_kwargs()); r = ET.Element("mujoco"); ET.SubElement(r, "compiler", inertiagrouprange="0 0", angle="radian", autolimits="true")
    for t in ("default", "asset"): r.extend(o.root.findall(t))
    ET.SubElement(r, "worldbody").append(o.get_obj()); m = mujoco.MjModel.from_xml_string(ET.tostring(r, encoding="unicode"))
    with tempfile.NamedTemporaryFile(suffix=".xml") as t: mujoco.mj_saveLastXML(t.name, m); q = mujoco.MjModel.from_xml_string(open(t.name).read())
    b = int(m.body_mass.argmax()); A, B = tensor(m, b), tensor(q, b); print(a, m.body_inertia[b], q.body_inertia[b], "tensor difference / largest value: %.1e" % (abs(A - B).max() / abs(A).max()))
