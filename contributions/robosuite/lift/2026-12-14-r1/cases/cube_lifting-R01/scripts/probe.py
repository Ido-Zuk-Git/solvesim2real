"""Whole-episode probe of one model setting (applied by model_hook before the replay).
Reports the cube's yaw about the hand's approach axis, relative to the hand, over the hold.
usage: probe.py --seed 1 --set NAME=VALUE [...] --out FILE.json
NAME: impratio | noslip | padsolref (two numbers 'a,b' for both finger pads) | fingersolref (finger meshes) | fingerfrictionloss (both finger slide joints, N)"""
import argparse, json, sys, os
import numpy as np, mujoco
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "cases", "cube_lifting"))
from run import run_episode  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--set", nargs="*", default=[]); ap.add_argument("--out", required=True); a = ap.parse_args()
def hook(env):
    m = env.sim.model._model
    for s in a.set:
        k, v = s.split("=")
        if k == "impratio": m.opt.impratio = float(v)
        elif k == "noslip": m.opt.noslip_iterations = int(v)
        elif k in ("padsolref", "fingersolref"):
            names = ["gripper0_right_finger1_pad_collision", "gripper0_right_finger2_pad_collision"] if k == "padsolref" \
                else ["gripper0_right_finger1_collision", "gripper0_right_finger2_collision"]
            for n in names: m.geom_solref[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)] = [float(x) for x in v.split(",")]
        elif k == "fingerfrictionloss":
            for n in ("gripper0_right_finger_joint1", "gripper0_right_finger_joint2"):
                m.dof_frictionloss[m.jnt_dofadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)]] = float(v)
        else: raise SystemExit("unknown " + k)
rec = {"t": [], "yaw": [], "ph": [], "f1": []}; st = {}
def on_step(env, k, phase):
    m, d = env.sim.model._model, env.sim.data._data
    if not st:
        st["h"] = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "gripper0_right_right_gripper")
        st["c"] = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "cube_main")
    R = d.xmat[st["h"]].reshape(3, 3).T @ d.xmat[st["c"]].reshape(3, 3)
    rec["t"].append(d.time); rec["yaw"].append(np.degrees(np.arctan2(R[1, 0], R[0, 0]))); rec["ph"].append(phase == "hold"); rec["f1"].append(d.qpos[7])
res = run_episode(a.seed, on_step=on_step, model_hook=hook)
t, y, ph, f1 = (np.array(rec[k]) for k in ("t", "yaw", "ph", "f1")); y = np.degrees(np.unwrap(np.radians(y)))
h0 = int(np.argmax(ph))
out = {"seed": a.seed, "set": a.set, "hold_start_s": float(t[h0]), "yaw_change_in_hold_deg": float(y[-1] - y[h0]),
       "yaw_rate_in_hold_deg_s": float(np.degrees(np.polyfit(t[h0:], np.radians(y[h0:]), 1)[0])),
       "finger1_change_in_hold_mm": float((f1[-1] - f1[h0]) * 1e3), "cube_height_mm": res["cube_height_mm"]}
open(a.out, "w").write(json.dumps(out)); print(json.dumps(out))
