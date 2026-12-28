"""slam.py OUT.json: (PYTHONPATH=<export>) every hinged outer door let go 0.15 rad open closing at 1 rad/s, and at 0.3 rad/s: where it is after 3 s."""
import json, os, sys
import mujoco, numpy as np, robocasa
from robocasa.models.fixtures import Fridge
root = os.path.join(robocasa.models.assets_root, "fixtures/fridges"); out = []
for name in sorted(os.listdir(root)):
    f = Fridge(xml="fixtures/fridges/" + name, name="fridge")
    for e in list(f.actuator): f.actuator.remove(e)
    f.actuator.extend(getattr(f, "door_seals", [])); f.root.find("compiler").set("inertiagrouprange", "0 0")
    m = mujoco.MjModel.from_xml_string(f.get_xml()); d = mujoco.MjData(m)
    for j in range(m.njnt):
        if m.jnt_type[j] != 3 or not m.joint(j).name.endswith("door_joint"): continue
        r = dict(fridge=name, joint=m.joint(j).name)
        for v in (1., .3):
            mujoco.mj_resetData(m, d); d.qpos[m.jnt_qposadr[j]] = .15; d.qvel[m.jnt_dofadr[j]] = -v; X = []
            for _ in range(1500): mujoco.mj_step(m, d); X.append(d.qpos[m.jnt_qposadr[j]])
            r[f"end_{v}"], r[f"min_{v}"] = round(float(X[-1]), 4), round(float(min(X)), 4)
        out.append(r)
json.dump(out, open(sys.argv[1], "w"), indent=0)
for v in ("1.0", "0.3"):
    E = [r["end_" + v] for r in out]; print(len(E), "doors at", v, "rad/s: end shut (<0.01 rad)", sum(abs(e) < .01 for e in E), "median end", np.median(E), "max", max(E), "deepest", min(r["min_" + v] for r in out))
