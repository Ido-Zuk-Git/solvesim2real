"""bench.py REPO --out F.json [--solref "a b"] [--solimp "a b c"]: every gripper of REPO alone, no gravity.
The base hangs on a joint of 1e6 kg: a base welded to the world would switch off the filter of hand-finger contacts.
push: hand commanded open, after 1 s a constant generalized force on the first driven joint only, towards closing, 1 s;
      reported: the driven joints' travel from open (joint units) and their mismatch.
free: open -> close -> open without contact; reported: largest mismatch and the time to 95 % of the closing travel.
Mismatch = |s1*q1 - s2*q2| where s maps each driven joint to its closing direction."""
import argparse, json, sys
import numpy as np
p = argparse.ArgumentParser(); p.add_argument("repo"); p.add_argument("--out", required=True)
p.add_argument("--solref"); p.add_argument("--solimp"); a = p.parse_args()
sys.path.insert(0, a.repo)
import mujoco
import robosuite; assert robosuite.__file__.startswith(a.repo), robosuite.__file__
from robosuite.models.grippers import GRIPPER_MAPPING
from robosuite.models.world import MujocoWorldBase
from robosuite.utils.mjcf_utils import new_joint
PUSH = {"PandaGripper": 25, "RethinkGripper": 25, "Robotiq85Gripper": 3, "Robotiq140Gripper": 3, "XArm7Gripper": 3}
res = {}
for name, cls in GRIPPER_MAPPING.items():
    if name is None: continue
    g = cls(); w = MujocoWorldBase(); [b.insert(0, new_joint(name=f'hold{i}', type='slide', axis='0 0 1', armature='1e6')) for i, b in enumerate(g.worldbody) if b.tag == 'body']; w.merge(g); m = w.get_model(); m.opt.gravity[:] = 0
    r = {"neq": int(m.neq), "nu": int(m.nu), "njnt": int(m.njnt)}
    links = [i for i in range(m.neq) if m.eq_type[i] == mujoco.mjtEq.mjEQ_JOINT]
    r["joint_links"] = [[m.joint(m.eq_obj1id[i]).name, m.joint(m.eq_obj2id[i]).name] for i in links]
    for i in links:
        if a.solref: m.eq_solref[i] = [float(x) for x in a.solref.split()]
        if a.solimp: m.eq_solimp[i][:3] = [float(x) for x in a.solimp.split()]
    if name in PUSH:
        if name == "XArm7Gripper": j = [[k for k in range(m.njnt) if m.joint(k).name.endswith(s)][0] for s in ("left_driver_joint", "right_driver_joint")]
        else: j = [int(m.actuator_trnid[k, 0]) for k in range(2)]
        q = [m.jnt_qposadr[k] for k in j]; v = [m.jnt_dofadr[k] for k in j]
        lo, hi = m.actuator_ctrlrange.T
        def cmd(act):   # as the grip controller: action through format_action, scaled to the control range
            u = np.atleast_1d(g.format_action(np.array([act]))); d.ctrl[:] = (hi + lo) / 2 + u * (hi - lo) / 2
        def init(d): d.qpos[[m.jnt_qposadr[k] for k in range(m.njnt) if not m.joint(k).name.startswith('hold')]] = g.init_qpos
        def run(act, T, f=0.0, log=None):
            for _ in range(round(T / m.opt.timestep)):
                cmd(act); d.qfrc_applied[v[0]] = f; mujoco.mj_step(m, d)
                if log is not None: log.append(d.qpos[q].copy())
        d = mujoco.MjData(m); init(d)
        L = []; run(-1, 1.5); op = d.qpos[q].copy(); run(1, 2.0, log=L); cl = d.qpos[q].copy()
        s = np.sign(cl - op); L = np.array(L); tr = (L - op) * s; span = (cl - op) * s
        L2 = []; run(-1, 2.0, log=L2); L2 = (np.array(L2) - op) * s
        r["free"] = {"open": op.tolist(), "closed": cl.tolist(), "max_mismatch": float(max(np.ptp(tr, axis=1).max(), np.ptp(L2, axis=1).max())),
                     "t95_close_s": [float((np.argmax(tr[:, k] > .95 * span[k]) + 1) * m.opt.timestep) for k in range(2)]}
        d = mujoco.MjData(m); init(d)
        g.current_action = np.zeros_like(np.atleast_1d(g.current_action)); run(-1, 1.5); op = d.qpos[q].copy()
        P = []; run(-1, 1.0, f=PUSH[name] * s[0], log=P); P = (np.array(P) - op) * s
        r["push"] = {"force": PUSH[name], "end_travel": P[-1].tolist(), "max_mismatch": float(np.ptp(P, axis=1).max())}
    res[name] = r
json.dump(res, open(a.out, "w"), indent=1)
for n, r in res.items(): print(n, json.dumps({k: v for k, v in r.items() if k in ("joint_links", "free", "push")}))
