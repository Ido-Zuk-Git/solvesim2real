"""survey.py OUT.jsonl: (PYTHONPATH=<export>) every fridge model built by RoboCasa's Fridge class, unscaled: per outer door
(joint name contains "door") its compiled mass, hinge inertia, face, handle arm, and the seal's force at the handle if present."""
import glob, json, os, sys
import mujoco, numpy as np
import robocasa
from robocasa.models.fixtures.fridge import Fridge
import xml.etree.ElementTree as ET

out = []
root = os.path.join(os.path.dirname(robocasa.__file__), "models/assets/fixtures/fridges")
for f in sorted(glob.glob(root + "/*/model.xml")):
    name = f.split("/")[-2]
    fx = Fridge(xml="fixtures/fridges/" + name, name="fridge")
    for e in list(fx.actuator):
        fx.actuator.remove(e)
    for s in getattr(fx, "door_seals", []):
        fx.actuator.append(s)
    m = mujoco.MjModel.from_xml_string(fx.get_xml().replace("<compiler ", '<compiler inertiagrouprange="0 0" ', 1))  # as robosuite's base.xml
    d = mujoco.MjData(m); mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, M, d.qM)
    for j in range(m.njnt):
        jn = m.joint(j).name
        if "door" not in jn and "drawer" not in jn:
            continue
        b, a = m.jnt_bodyid[j], m.jnt_dofadr[j]
        g = [k for k in range(m.ngeom) if m.geom_bodyid[k] == b and m.geom_group[k] == 0]
        ext = np.array([np.abs(d.geom_xmat[k].reshape(3, 3) @ np.diag(m.geom_size[k] if m.geom_type[k] == 6 else m.geom_size[k][[0, 0, 1]])).sum(1) for k in g])
        lo, hi = (d.geom_xpos[g] - ext).min(0), (d.geom_xpos[g] + ext).max(0)
        h = [k for k in g if "handle" in m.geom(k).name]
        hinge = m.jnt_type[j] == 3
        arm = max((np.hypot(*(d.geom_xpos[k] - d.xanchor[j])[:2]) for k in h), default=0) if hinge else 1.0
        d.qfrc_applied[:] = 0
        F = []
        for q in (0, .01, .02, .035, .07, .2) if hinge else (0, .005, .01, .02, .04, .2):
            d.qpos[:] = 0; d.qpos[m.jnt_qposadr[j]] = q; d.qvel[:] = 0; mujoco.mj_forward(m, d)
            F.append(round(float(d.qfrc_actuator[a]), 2))
        out.append(dict(fridge=name, joint=jn[7:], type="hinge" if hinge else "slide", mass=round(float(m.body_subtreemass[b]), 2),
                        I=round(float(M[a, a]), 3), ext=[round(float(x), 3) for x in hi - lo], arm=round(float(arm), 3),
                        nsolids=len(g), nhandle=len(h), friction=float(m.dof_frictionloss[a]), seal=F))
open(sys.argv[1], "w").write("\n".join(map(json.dumps, out)) + "\n")
