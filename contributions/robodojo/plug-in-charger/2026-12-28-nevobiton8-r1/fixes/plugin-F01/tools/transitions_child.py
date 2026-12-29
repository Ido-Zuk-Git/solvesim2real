"""Every transition of the arm's command path, on the right arm of plug_in_charger after its reset (transitions.py starts it).
Joints 2 and 6 move at 1 and 2 rad/s.  Reported per phase: the largest |angle - commanded target| at the end of a command, and
for the resting phases also the angle still missing at the end.  Rates: physics steps per command 10 (the benchmark), 20 and 5."""
import argparse, json, os, sys
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser()
for k in ("--scene-dir", "--layout", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
sys.path[:0] = [a.scene_dir]
import episode
npy = lambda x: x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)


def main():
    import torch
    episode.stub_modules(); app = episode.launch(0); env = episode.make_env(app, 0); episode.no_capture(env)
    env.seed_manager.seed_info[0] = {"scene_layout": a.layout}
    env.is_episode_end, env.step_lim = (lambda: False), 10**9
    res = {}
    env.reset(seed=[0]); env.run_reward(); start = None
    for n in (10, 20, 5):
        env.obs_manager.collect_interval = 10.0
        rm = env.robot_manager
        arms = {r.arm_name.split("_")[0]: (r, rm.robot_key[i]) for i, r in enumerate(rm.robot_list)}
        r, art = arms["right"]
        q = lambda: npy(art.data.joint_pos[0])[r.arm_joint_indices].astype(float)
        goal = {s: npy(k.data.joint_pos[0])[b.arm_joint_indices].astype(float) for s, (b, k) in arms.items()}
        if start is None: start = goal["right"].copy()
        else:  # back to the start pose and 2 s of rest; a second reset is refused, as the moved arm disturbs the settling
            g0 = goal["right"].copy()
            for i in range(100):
                goal["right"] = g0 + (start - g0) * min(1.0, (i + 1) / 50)
                env.take_action({**{f"{s}_arm_joint_state": g for s, g in goal.items()}, **{f"{s}_ee_joint_state": np.array([1.0]) for s in goal}})
        env.obs_manager.collect_interval = float(n)
        T = n * 0.004; d = np.array([0, 1.0, 0, 0, 0, 2.0]) * T; out = {}
        def send(move):
            goal["right"] = goal["right"] + move
            env.take_action({**{f"{s}_arm_joint_state": g for s, g in goal.items()}, **{f"{s}_ee_joint_state": np.array([1.0]) for s in goal}})
        def skip():  # as after a failed inverse kinematics: no arm command, the last one is held
            c = {rm.process_name(b.gripper_name): {"position": [b.gripper_scale[1], b.gripper_scale[1] * b.gripper_move["mimic"][1] + b.gripper_move["mimic"][2]]} for b, _ in arms.values()}
            rm.control_manager.push([0], [env.process_control_info(c, 0)])
            while not env.have_empty([0]): env.step(env_idx_list=[0])
        def phase(name, m, f):
            e = []
            for _ in range(m): f(); e.append((q() - goal["right"])[[1, 5]])
            e = np.array(e); out[name] = {"largest": np.abs(e).max(0).round(4).tolist(), "last": e[-1].round(4).tolist()}
        k = round(0.4 / T); rest = np.zeros(6)
        phase("first command (at 25 Hz: after the reset)", 1, lambda: send(d)); phase("moving up", k, lambda: send(d)); phase("stop", 3 * k, lambda: send(rest))
        phase("moving down", k // 2, lambda: send(-d)); phase("reversal to up", k // 2, lambda: send(d)); phase("stop 2", 3 * k, lambda: send(rest))
        phase("moving down 2", k // 2, lambda: send(-d)); phase("commands missing after a move", 3 * k, skip); phase("next command", 1, lambda: send(d)); phase("rest", 3 * k, lambda: send(rest))
        tau = torch.zeros(1, 6); tau[0, 1] = 3.0; tau[0, 5] = 0.2
        art.set_joint_effort_target(tau.to(art.device), joint_ids=r.arm_joint_indices)
        phase("load of 3 and 0.2 N m, at rest", 3 * k, lambda: send(rest)); phase("moving down under load", k // 2, lambda: send(-d)); phase("stop under load", 3 * k, lambda: send(rest))
        art.set_joint_effort_target(0 * tau.to(art.device), joint_ids=r.arm_joint_indices)
        res[str(n)] = out
    (Path(a.out) / "child.json").write_text(json.dumps(res)); sys.stdout.flush(); os._exit(0)


try: main()
except BaseException:
    import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
