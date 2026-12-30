"""How closely a replay follows its recording: joint angles after each control step, replay (logged) minus recording.
usage: track.py RUN_DIR ...   prints the largest arm-joint difference (rad) per tenth of the episode, and when it first exceeds 0.005 / 0.02 rad"""
import json, sys, numpy as np
from pathlib import Path
W = Path(__file__).resolve().parents[4]
for d in sys.argv[1:]:
    s = json.load(open(d + "/run.json"))["seed"]; L = [json.loads(l) for l in open(W / f"recorded/layout-{s}.states.jsonl")]
    L = [l for l in L if "action" in l]; Z = np.load(d + "/log/state.npz"); ix = Z["control_index"] - 1; n = min(len(ix), len(L))
    R = np.array([l["left_arm_joint_state"] + l["right_arm_joint_state"] for l in L[:n]])
    S = np.concatenate([Z["left_joint_pos"][ix[:n], :6], Z["right_joint_pos"][ix[:n], :6]], 1)
    g = lambda k: np.array([l[k][0] for l in L[:n]])
    e = np.abs(S - R).max(1); f = lambda x: (int(np.argmax(e > x)) if (e > x).any() else None)
    print(d, "steps", n, "max |diff| per tenth", [round(float(v.max()), 4) for v in np.array_split(e, 10)], "first step >0.002:", f(.002), ">0.005:", f(.005), ">0.02:", f(.02))
