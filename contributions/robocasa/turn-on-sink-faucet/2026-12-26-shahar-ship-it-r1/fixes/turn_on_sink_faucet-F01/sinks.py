"""sinks.py OUT.json [--without ATTRIBUTE]: every sink model of RoboCasa loaded by its own Sink class, alone (no robot, no kitchen), with contacts off.
For each: the compiled values of both lever hinges; how far the untouched lever sinks in 10 s; the time to 0.40 rad under constant torques;
how long and far it coasts from 0.2 and 1 rad/s; whether other joints keep their XML values.  Run with sim/tools/pyrun.py; $PJL_VERSION picks the RoboCasa clone;
--without leaves one attribute out of the fix, to show that it is needed."""
import glob, json, os, statistics as st, sys
import mujoco, numpy as np, robocasa
from robocasa.models.fixtures import Sink
from robosuite.models.world import MujocoWorldBase

root = os.path.join(robocasa.models.assets_root, "fixtures/sinks"); res = {}
if "--without" in sys.argv:
    import robocasa.models.fixtures.sink as sink_module
    del sink_module.HANDLE_JOINT_DYNAMICS[sys.argv[sys.argv.index("--without") + 1]]
def sim(m, a, tau, n, q0=0.0):
    d = mujoco.MjData(m); d.qpos[a[0]] = q0; t = None
    for k in range(n):
        d.qfrc_applied[a[1]] = tau
        mujoco.mj_step(m, d)
        if t is None and d.qpos[a[0]] > 0.40: t = round(d.time, 3)
    return t, float(d.qpos[a[0]]), int(sum(w.number for w in d.warning))
def coast(m, a, w0):   # free turning after a push that left the lever at w0 rad/s: time until it is below 1 % of w0, and the angle
    d = mujoco.MjData(m); d.qpos[a[0]] = 0.05; d.qvel[a[1]] = w0
    while d.time < 5 and abs(d.qvel[a[1]]) > 0.01 * w0: mujoco.mj_step(m, d)
    return d.time, float(d.qpos[a[0]] - 0.05)
for p in sorted(glob.glob(root + "/*/model.xml")):
    s = Sink(xml=os.path.relpath(p, robocasa.models.assets_root), name="sink"); w = MujocoWorldBase(); w.merge_assets(s); w.worldbody.append(s.get_obj())
    m = mujoco.MjModel.from_xml_string(w.get_xml()); m.opt.timestep = 0.002
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT)
    pre = s.naming_prefix; r = {}
    for n in ("handle_joint", "handle_temp_joint"):
        j = m.joint(pre + n); i = j.dofadr[0]
        r[n] = [float(m.dof_armature[i]), float(m.dof_frictionloss[i]), float(m.dof_damping[i]), float(m.dof_solimp[i][0]), float(m.dof_solimp[i][1])]
        r[n + "_own_inertia"] = float(m.dof_M0[i] - m.dof_armature[i])
    a = (m.joint(pre + "handle_joint").qposadr[0], m.joint(pre + "handle_joint").dofadr[0])
    b = (m.joint(pre + "handle_temp_joint").qposadr[0], m.joint(pre + "handle_temp_joint").dofadr[0])
    r["spout"] = [float(m.dof_armature[m.joint(pre + "spout_joint").dofadr[0]]), float(m.dof_damping[m.joint(pre + "spout_joint").dofadr[0]])]
    r["sink_from_closed_10s"] = sim(m, a, 0, 5000)[1]
    r["sink_from_open_10s"] = sim(m, a, 0, 5000, 0.45)[1] - 0.45
    for tau in (0.15, 0.4, 0.45, 0.9, 1.5): t, q, wn = sim(m, a, tau, 1000); r[f"open_s_{tau}"] = t; r["warnings"] = r.get("warnings", 0) + wn
    r["temp_after_0.45"] = sim(m, b, 0.45, 1000)[1]
    r["coast_s_from_0.2rad_s"], r["coast_rad_from_0.2rad_s"] = coast(m, a, 0.2)
    r["coast_s_from_1rad_s"], r["coast_rad_from_1rad_s"] = coast(m, a, 1.0)
    res[os.path.basename(os.path.dirname(p))] = r
def rng(k):
    v = [r[k] for r in res.values()]; n = [x for x in v if x is not None]
    return {"n": len(v), "none": len(v) - len(n), "min": min(n, default=None), "median": st.median(n) if n else None, "max": max(n, default=None)}
S = {k: rng(k) for k, v in next(iter(res.values())).items() if not isinstance(v, list)}
for k in ("handle_joint", "handle_temp_joint", "spout"): S[k] = sorted({tuple(r[k]) for r in res.values()})
S["robocasa"] = robocasa.__file__; json.dump({"summary": S, "sinks": res}, open(sys.argv[1], "w"), indent=1)
print(json.dumps(S, indent=1))
