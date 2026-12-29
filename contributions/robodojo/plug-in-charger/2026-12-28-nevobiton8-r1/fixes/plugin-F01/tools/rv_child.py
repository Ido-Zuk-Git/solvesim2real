"""Reviewer's own check: replay N steps of a recorded demo, then on every X5 arm a known joint torque: deflection = torque / stiffness."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser()
for k in ("--scene-dir", "--task", "--layout", "--out", "--replay"): ap.add_argument(k, required=True)
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--steps", type=int, default=150); ap.add_argument("--probe", type=int, default=1)
a = ap.parse_args()
sys.path[:0] = [a.scene_dir]
import episode
episode.TASK = a.task
npy = lambda x: x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)

def main():
    import h5py, torch
    episode.stub_modules(); app = episode.launch(0); env = episode.make_env(app, 0); episode.no_capture(env)
    env.seed_manager.seed_info[a.seed] = {"scene_layout": a.layout}
    env.reset(seed=[a.seed]); env.run_reward()
    rm = env.robot_manager
    arts = [(r, rm.robot_key[i]) for i, r in enumerate(rm.robot_list)]
    x5 = {r.arm_name.split("_")[0]: (r, k) for r, k in arts if r.type == "target"}
    h = hashlib.sha256(); inner = env.sim.sim_step; n = 0
    def step(render=True):
        nonlocal n
        z = inner(render=render); n += 1
        for _, k in arts:
            h.update(npy(k.data.joint_pos[0]).astype(np.float32).tobytes())
        return z
    env.sim.sim_step = step
    env.is_episode_end, env.step_lim = (lambda: False), 10**9
    f = h5py.File(a.replay)
    act = {s: (f[f"action/{s}_arm_joint_states"][:], f[f"action/{s}_ee_joint_states"][:]) for s in x5}
    N = min(a.steps, len(act["left"][0])); err = {s: [] for s in x5}; t0 = time.monotonic()
    for i in range(N):
        env.take_action({f"{s}_{k}_joint_state": np.asarray(act[s][j][i], float) for s in x5 for j, k in enumerate(("arm", "ee"))})
        for s, (r, k) in x5.items(): err[s].append(np.abs(npy(k.data.joint_pos[0])[r.arm_joint_indices] - act[s][0][i]))
    wall = time.monotonic() - t0
    env.sim.sim_step = inner
    out = {"task": a.task, "state_hash": h.hexdigest(), "steps": n, "wall_s": wall, "joint_err_p95_rad": {s: np.percentile(e, 95, 0).round(4).tolist() for s, e in err.items()},
           "joint_err_max_rad": {s: np.max(e, 0).round(4).tolist() for s, e in err.items()},
           "support": [r.arm_name for r, _ in arts if r.type != "target"]}
    if a.probe:
        dt = 0.004; goal = torch.tensor([[0.0, 1.0, 1.0, -0.3, 0.2, 0.2]]); tau = torch.tensor([[3.0, 3.0, 3.0, 1.0, 0.5, 0.2]])
        S = {s: npy(k.data.joint_pos[0])[r.arm_joint_indices].copy() for s, (r, k) in x5.items()}
        log = {s: [] for s in x5}
        def run(T, u=None, t=None):
            for i in range(int(T / dt)):
                for s, (r, k) in x5.items():
                    w = 1.0 if u is None else (i + 1) / int(u / dt); w = min(w, 1.0)
                    q = torch.tensor(S[s])[None].float() * (1 - w) + goal * w if u else goal
                    k.set_joint_position_target(q.to(k.device), joint_ids=r.arm_joint_indices)
                    k.set_joint_velocity_target(torch.zeros(1, 6, device=k.device), joint_ids=r.arm_joint_indices)
                    k.set_joint_effort_target((tau if t else 0 * tau).to(k.device), joint_ids=r.arm_joint_indices)
                inner(render=False)
                for s, (r, k) in x5.items(): log[s].append(npy(k.data.joint_pos[0])[r.arm_joint_indices].copy())
        run(2.0, u=1.5); run(4.0); n0 = len(log["left"]); run(5.0, t=True); n1 = len(log["left"]); run(2.0)
        out["static"] = {}
        for s in x5:
            L = np.array(log[s]); q0 = L[n0 - 125:n0].mean(0); q1 = L[n1 - 250:n1].mean(0)
            d = q1 - q0; ring = L[n1:, 1] - q0[1]
            z = np.where(np.diff(np.sign(ring)) != 0)[0]
            out["static"][s] = {"deflection_rad": d.round(5).tolist(), "stiffness_measured": (npy(tau)[0] / d).round(1).tolist(),
                                "ring_joint2_hz": round(float((min(len(z), 5) - 1) / 2 / ((z[min(len(z), 5) - 1] - z[0]) * dt)), 2) if len(z) > 2 else None}
        np.savez_compressed(Path(a.out) / "probe.npz", **{s: np.array(v) for s, v in log.items()})
    (Path(a.out) / "child.json").write_text(json.dumps(out)); sys.stdout.flush(); os._exit(0)
try: main()
except BaseException:
    import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
