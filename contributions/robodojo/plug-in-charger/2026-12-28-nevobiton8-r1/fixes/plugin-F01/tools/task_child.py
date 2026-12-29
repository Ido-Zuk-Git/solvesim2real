"""One episode of another RoboDojo task with its X5 arms, inside the environment's Python (task_run.py starts it).  It builds the
benchmark's environment with the scene's own code (cases/plugin/episode.py), then either replays recorded joint commands
(--replay FILE.hdf5: the published demonstration's actions, a fixed number of steps, no early end) or runs a scripted controller
(--script stack_blocks) until the benchmark's own success test or step limit ends the episode."""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--scene-dir", required=True)
ap.add_argument("--task", required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--layout", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--replay")
ap.add_argument("--script")
ap.add_argument("--steps", type=int)
ap.add_argument("--resets", type=int, default=1)
a = ap.parse_args()
sys.path[:0] = [a.scene_dir, str(Path(__file__).resolve().parent)]
import episode  # noqa: E402

episode.TASK = a.task
npy = lambda x: x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)  # noqa: E731


def main():
    episode.stub_modules()
    app = episode.launch(0)
    from kin import fk, pose

    env = episode.make_env(app, 0)
    episode.no_capture(env)
    env.seed_manager.seed_info[a.seed] = {"scene_layout": str(a.layout)}
    for _ in range(a.resets):
        env.reset(seed=[a.seed])
    env.run_reward()
    rm = env.robot_manager
    arts = {r.arm_name: (r, rm.robot_key[i]) for i, r in enumerate(rm.robot_list)}
    target = {n.split("_")[0]: v for n, v in arts.items() if v[0].type == "target"}
    base = {s: pose(r.default_root_pos, r.default_root_rot) for s, (r, _) in target.items()}
    gains = {}
    for n, (r, art) in arts.items():
        v = art.root_physx_view
        gains[n] = {"robot": r.robot_name, "joints": list(art.joint_names), "stiffness": npy(v.get_dof_stiffnesses())[0].tolist(),
                    "damping": npy(v.get_dof_dampings())[0].tolist(), "armature": npy(v.get_dof_armatures())[0].tolist(),
                    "max_force": npy(v.get_dof_max_forces())[0].tolist(), "max_velocity": npy(v.get_dof_max_velocities())[0].tolist(),
                    "buffers": {k: npy(getattr(art.data, k))[0].tolist() for k in ("default_joint_stiffness", "default_joint_damping")}}
    import omni.usd
    from pxr import UsdPhysics

    drives = {}  # force or acceleration drive, per joint of every arm (the unit of a gain depends on it)
    for p in omni.usd.get_context().get_stage().Traverse():
        if "/robot" in str(p.GetPath()) and p.IsA(UsdPhysics.Joint):
            for ax in ("angular", "linear"):
                if p.HasAPI(UsdPhysics.DriveAPI, ax):
                    drives[str(p.GetPath()).split("/World/envs/env_0/")[-1]] = f"{ax} {UsdPhysics.DriveAPI(p, ax).GetTypeAttr().Get()}"
    h, n, rows = hashlib.sha256(), 0, {n: [] for n in arts}
    inner = env.sim.sim_step

    def step(render=True):
        nonlocal n
        r = inner(render=render)
        n += 1
        for k, (_, art) in arts.items():
            q = npy(art.data.joint_pos[0]).astype(np.float32)
            h.update(q.tobytes())
            rows[k].append(q)
        return r

    env.sim.sim_step = step
    qnow = lambda: {s: npy(art.data.joint_pos[0])[r.arm_joint_indices].astype(float) for s, (r, art) in target.items()}  # noqa: E731
    res = {}
    if a.replay:
        import h5py

        f = h5py.File(a.replay)
        act = {s: (f[f"action/{s}_arm_joint_states"][:], f[f"action/{s}_ee_joint_states"][:]) for s in target}
        N = min(len(act["left"][0]), a.steps or 10**9)
        env.is_episode_end, env.step_lim = (lambda: False), 10**9  # a fixed number of steps on both sides
        err, dq = {s: [] for s in target}, {s: [] for s in target}
        t0 = time.monotonic()
        for i in range(N):
            env.take_action({f"{s}_{k}_joint_state": np.asarray(act[s][j][i], float) for s in target for j, k in enumerate(("arm", "ee"))})
            q = qnow()
            for s in target:
                g = act[s][0][i].astype(float)
                dq[s].append(np.abs(q[s] - g))
                err[s].append(np.linalg.norm(fk(base[s], q[s])[:3, 3] - fk(base[s], g)[:3, 3]) * 1e3)
        wall = time.monotonic() - t0
        for s in target:
            e = np.array(err[s])
            res[s] = {"hand_error_mm": {"median": float(np.median(e)), "p95": float(np.percentile(e, 95)), "max": float(e.max())},
                      "joint_error_max_rad": np.max(dq[s], 0).round(4).tolist()}
        res["success"] = None
    else:
        import scripted

        gen = getattr(scripted, a.script)(env, base, qnow)
        act = next(gen)
        t0 = time.monotonic()
        while not env.end_flag[0]:
            env.take_action({f"{s}_{k}_joint_state": np.atleast_1d(v) for s, qg in act.items() for k, v in zip(("arm", "ee"), qg)})
            act = gen.send(None)
        wall = time.monotonic() - t0
        res = {"success": int(bool(env.success[0])), "action_steps": int(env.take_action_cnt[0]), **scripted.measure(env)}
    np.savez_compressed(a.out / "joints.npz", **{k: np.array(v) for k, v in rows.items()})
    support = {k: hashlib.sha256(np.array(v).tobytes()).hexdigest() for k, v in rows.items() if arts[k][0].type != "target"}
    (a.out / "child.json").write_text(json.dumps({"task": a.task, "seed": a.seed, "episode_wall_s": wall, "steps": n, "state_hash": h.hexdigest(),
                                                  "support_arm_hash": support, "result": res, "gains": gains, "drives": drives}))
    sys.stdout.flush()
    os._exit(0)


try:
    main()
except BaseException:
    import traceback

    traceback.print_exc()
    sys.stderr.flush()
    os._exit(1)
