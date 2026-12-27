"""replay.py RUN_JSON OUT.json SEED [SEED ...]: the demonstrator's own recorded actions, played back open loop (no controller of this scene:
nothing is read from the state).  RUN_JSON: a run.json whose export is the simulator to use.  One line per seed."""
import json, os, sys
from pathlib import Path
import numpy as np
E = json.load(open(sys.argv[1]))["export"]; sys.path[:0] = [E + "/robosuite", E + "/robocasa", "cases/open_drawer"]
os.environ["MUJOCO_GL"] = "disabled"
import run as scene
import robocasa; assert robocasa.__file__.startswith(E), robocasa.__file__
res = {}
for seed in map(int, sys.argv[3:]):
    demo = scene.SEEDS["default"][str(seed)]
    with np.load(scene.HERE / "inputs" / f"demo_{demo:03d}.npz") as z: inp = {k: z[k] for k in z.files}
    np.random.seed(seed); env = scene.make_env(seed, json.loads(str(inp["meta"]))); scene.set_state(env, inp)
    cc = env.robots[0].composite_controller; sl = {k: slice(*v) for k, v in cc._action_split_indexes.items()}
    q = env.sim.model.get_joint_qpos_addr(f"{env.drawer.name}_slidejoint"); ok, top = False, 0.
    n = len(inp["action_grip"])
    for i in range(n + 10):
        j = min(i, n - 1); a = np.zeros(env.action_dim); a[-1] = -1
        a[sl["right"]] = np.concatenate([inp["action_pos"][j], inp["action_rot"][j]]) if i < n else 0; a[sl["right_gripper"]] = inp["action_grip"][j]
        env.step(a); ok |= bool(env._check_success()); top = max(top, -float(env.sim.data._data.qpos[q]))
    res[seed] = dict(demo=int(demo), success=int(ok), max_opening_mm=round(top * 1e3, 1)); print(seed, res[seed], flush=True)
    env.close(); del env
json.dump(dict(export=E, results=res), open(sys.argv[2], "w"), indent=1)
