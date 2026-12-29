"""door_dynamics.py OUT.json: (PYTHONPATH=<fixed export>) every outer door of every model on its own, 2 ms steps: smallest steady pull at the
handle that opens it, whether it re-closes from a slight opening, whether a slam rebounds past the seal, and energy of the free door."""
import glob, json, os, statistics as st, sys
import mujoco, numpy as np, robocasa
from robocasa.models.fixtures import Fridge
root = os.path.join(robocasa.models.assets_root, "fixtures/fridges"); out = []
for name in sorted(os.listdir(root)):
    f = Fridge(xml="fixtures/fridges/" + name, name="fridge")
    for e in list(f.actuator): f.actuator.remove(e)
    f.actuator.extend(getattr(f, "door_seals", [])); f.root.find("compiler").set("inertiagrouprange", "0 0")
    m = mujoco.MjModel.from_xml_string(f.get_xml()); m.opt.timestep = .002; d = mujoco.MjData(m)
    for i in range(m.nu):
        j = m.actuator_trnid[i, 0]; a, q, b = m.jnt_dofadr[j], m.jnt_qposadr[j], m.jnt_bodyid[j]; hinge = m.jnt_type[j] == 3
        fade = m.actuator_biasprm[i, 0] / -m.actuator_biasprm[i, 1]
        def run(q0, v0, F, T):
            mujoco.mj_resetData(m, d); d.qpos[q] = q0; d.qvel[a] = v0; d.qfrc_applied[a] = F; X = []
            for _ in range(int(T / .002)):
                mujoco.mj_step(m, d); X.append((d.qpos[q], d.qvel[a]))
            return np.array(X)
        lo, hi = 0., 100.
        while hi - lo > .05:
            c = (lo + hi) / 2
            if run(0, 0, c, .6)[-1, 0] > .5 * fade: hi = c
            else: lo = c
        slow, slam = run(.15 * fade, 0, 0, 3), run(2 * fade, -1. if hinge else -.5, 0, 3)
        out.append(dict(fridge=name, joint=m.joint(j).name, hinge=bool(hinge), break_force=round(hi, 2), static=round(float(-m.actuator_biasprm[i, 0]) + 1, 2),
                        recloses=bool(abs(slow[-1, 0]) < .1 * fade), slam_end=round(float(slam[-1, 0]), 4), slam_min=round(float(slam[:, 0].min()), 4), finite=bool(np.isfinite(slam).all())))
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(out), "doors; break force / (seal + friction):", min(r["break_force"] / r["static"] for r in out), max(r["break_force"] / r["static"] for r in out), "; reclose", sum(r["recloses"] for r in out), "; slam ends shut", sum(abs(r["slam_end"]) < .01 for r in out), "; worst penetration", min(r["slam_min"] for r in out), "; finite", all(r["finite"] for r in out))
