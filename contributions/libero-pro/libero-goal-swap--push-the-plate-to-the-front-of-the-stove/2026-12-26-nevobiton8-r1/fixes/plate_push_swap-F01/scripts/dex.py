"""dex.py REPO --out F.json : the index finger (proximal, distal) of the Inspire and Fourier hands, which robosuite drives from one action.
push: hand commanded open, 1 N m on the distal joint only, closing, 1 s. free: open -> close, t95 of both joints.
As is, and with a joint equality distal = ratio * proximal (ratio of the control ranges, Menagerie's solref/solimp)."""
import argparse, json, sys
import numpy as np
p = argparse.ArgumentParser(); p.add_argument("repo"); p.add_argument("--out", required=True); a = p.parse_args(); sys.path.insert(0, a.repo)
import mujoco, xml.etree.ElementTree as ET
from robosuite.models.grippers import GRIPPER_MAPPING
from robosuite.models.world import MujocoWorldBase
from robosuite.utils.mjcf_utils import new_joint
res = {}
for n in ("InspireLeftHand", "InspireRightHand", "FourierLeftHand", "FourierRightHand"):
    for link in (False, True):
        g = GRIPPER_MAPPING[n](); w = MujocoWorldBase()
        for i, b in enumerate(g.worldbody): b.insert(0, new_joint(name=f"hold{i}", type="slide", axis="0 0 1", armature="1e6"))
        w.merge(g); m = w.get_model()
        J = [k for k in range(m.njnt) if "index" in m.joint(k).name]; act = [[i for i in range(m.nu) if m.actuator_trnid[i, 0] == k][0] for k in J]
        hi = m.actuator_ctrlrange[act, 1]; k = float(hi[1] / hi[0])
        if link:
            w.equality.append(ET.Element("joint", joint1=m.joint(J[1]).name, joint2=m.joint(J[0]).name, polycoef=f"0 {k} 0 0 0", solref="0.005 1", solimp="0.95 0.99 0.001")); m = w.get_model()
        m.opt.gravity[:] = 0; q, v = m.jnt_qposadr[J], m.jnt_dofadr[J]; lo, up = m.actuator_ctrlrange.T
        def run(d, c, T, f=0.0):
            L = []
            for _ in range(round(T / m.opt.timestep)):
                d.ctrl[:] = up if c else lo; d.qfrc_applied[v[1]] = f; mujoco.mj_step(m, d); L.append(d.qpos[q].copy())
            return np.array(L)
        d = mujoco.MjData(m); op = run(d, 0, 1)[-1]; L = run(d, 1, 6) - op
        t95 = [round(float((np.argmax(L[:, i] > .95 * L[-1, i]) + 1) * m.opt.timestep), 3) for i in (0, 1)]
        d = mujoco.MjData(m); op = run(d, 0, 1)[-1]; P = run(d, 0, 1, 1.0)[-1] - op
        res[f"{n} {'linked' if link else 'as is'}"] = dict(joints=[m.joint(j).name for j in J], ratio=round(k, 4), t95_s=t95, push_travel_rad=P.round(4).tolist())
json.dump(res, open(a.out, "w"), indent=1); [print(k, r) for k, r in res.items()]
