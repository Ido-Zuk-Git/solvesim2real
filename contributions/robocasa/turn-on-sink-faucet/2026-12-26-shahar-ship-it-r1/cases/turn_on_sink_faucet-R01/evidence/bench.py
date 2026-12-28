"""bench.py OUT.json RUN [RUN ...]: no robot action, no hand: the kitchen as compiled for each run, a constant torque put directly on the
lever's opening hinge for 2 s, and the time until the water would run (0.40 rad)."""
import sys, json
sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
res = {}
for run in sys.argv[2:]:
    g = rlr_log.Log(run); m = g.model(); pre = g.names["key_bodies"][0][:-6]; j = m.joint(pre + "handle_joint"); r = {}
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT)
    for tau in (0.2, 0.45, 0.9, 1.1, 1.5, 2.0):
        d = mujoco.MjData(m); d.qpos[:] = g.qpos[0]; t = None
        for k in range(1000):
            d.qfrc_applied[j.dofadr[0]] = tau; mujoco.mj_step(m, d)
            if t is None and d.qpos[j.qposadr[0]] > 0.40: t = float(d.time); break
        r[tau] = {"opens_after_s": t, "angle_end": float(d.qpos[j.qposadr[0]])}
    res[run.rstrip("/").split("/")[-1]] = r
json.dump(res, open(sys.argv[1], "w"), indent=1); print(json.dumps(res))
