"""Opening of the gripper alone, closing for 2 and 6 s while pressed on a table, with its own motors or those of PR 893. usage: press_table.py PANDA_GRIPPER_XML_OF_893   (simulator by PYTHONPATH)"""
import re, sys, xml.etree.ElementTree as ET, mujoco, numpy as np
from robosuite.models.grippers import PandaGripper
from robosuite.utils.mjcf_utils import new_joint
o=ET.parse(sys.argv[1]).getroot()
for p893 in (0,1):
  for mu in ("own",):
    for push in (10,20,30,35,40):
      for steps in (1000,3000):
        g=PandaGripper(); root=ET.fromstring(g.get_xml())
        if p893:
            for k in ("finger_joint1","finger_joint2"):
                a=[e for e in root.iter("joint") if e.get("name","").endswith(k)][0]; b=[e for e in o.iter("joint") if e.get("name")==k][0]
                for q in ("damping","armature","frictionloss"):
                    if b.get(q): a.set(q,b.get(q))
                a=[e for e in root.find("actuator") if e.get("joint").endswith(k)][0]; b=[e for e in o.find("actuator") if e.get("joint")==k][0]
                for q,v in b.attrib.items():
                    if q not in ("name","joint"): a.set(q,v)
        for e in root.iter("geom"):
            if mu!="own" and "pad" in e.get("name",""): e.set("friction",mu+" 0.05 0.0001")
        root.find("./worldbody/body").insert(0,new_joint(name="hand",type="slide",axis="0 0 1",damping="1000"))
        ET.SubElement(root.find("worldbody"),"geom",type="box",size="0.2 0.2 0.05",pos="0 0 %.4f"%(float(root.find(".//body[@name='gripper0_leftfinger']").get("pos").split()[2])+0.105),friction="1 0.005 0.0001")
        ET.SubElement(root,"option",gravity="0 0 0",cone="elliptic",impratio="20")
        m=mujoco.MjModel.from_xml_string(ET.tostring(root,encoding="unicode")); d=mujoco.MjData(m); f=[m.joint(n).qposadr[0] for n in g.joints]
        d.qpos[f]=[.04,-.04]; d.ctrl[:]=[.04,-.04]; d.joint("hand").qfrc_applied[0]=push; mujoco.mj_step(m,d,250); d.ctrl[:]=0; mujoco.mj_step(m,d,steps)
        print("893" if p893 else "now","mu",mu,"push",push,"steps",steps,"gap %.1f"%(1e3*(d.qpos[f[0]]-d.qpos[f[1]])))
