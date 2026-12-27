"""transport.py: in TwoArmTransport (as is), the friction ratio of the wood trash cube resting in its wood bin (zero action, 1 s)."""
import json, sys
from pathlib import Path
sys.path.insert(0, json.load(open(Path(__file__).resolve().parent.parent / "runs/exports.json"))["without"])
import mujoco, numpy as np, robosuite
env = robosuite.make("TwoArmTransport", robots=["Panda", "Panda"], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
env.reset(); m, d = env.sim.model._model, env.sim.data._data; f = np.zeros(6)
for _ in range(20): env.step(np.zeros(env.action_dim))
for i, c in enumerate(d.contact[:d.ncon]):
    n = [m.geom(int(g)).name for g in (c.geom1, c.geom2)]
    if any(x.startswith("trash_") for x in n):
        mujoco.mj_contactForce(m, d, i, f); print(n, "mu", c.friction[0], "Fn %.4f N" % f[0], "Ft/Fn %.4f" % (np.hypot(f[1], f[2]) / max(f[0], 1e-9)))
