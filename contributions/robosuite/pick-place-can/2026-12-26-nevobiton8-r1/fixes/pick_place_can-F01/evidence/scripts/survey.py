"""survey.py EXPORT OUT.json ENV:ROBOTS[:GRIPPER] ...: seeded episodes of other robosuite environments, run on one export.

Every episode: 3 s of small seeded arm actions; the grippers get open (1 s), close (1 s), open (1 s). It writes the hash of all states,
and for each Franka hand the start delay and speed of the closing, the largest left/right offset and the solver warnings.
Run it with PYTHONPATH=EXPORT; ROBOTS: names joined by '+'."""
import hashlib, json, os, sys, time
import numpy as np
import robosuite
from robosuite.models.grippers.panda_gripper import PandaGripperBase

export, out = sys.argv[1], sys.argv[2]
assert os.path.realpath(robosuite.__file__).startswith(os.path.realpath(export)), robosuite.__file__
res = {}
for spec in sys.argv[3:]:
    name, robots, *g = spec.split(":")
    robots = robots.split("+")
    kw = dict(gripper_types=g[0]) if g else {}
    env = robosuite.make(name, robots=robots if len(robots) > 1 else robots[0], has_renderer=False, has_offscreen_renderer=False,
                         use_camera_obs=False, ignore_done=True, control_freq=20, seed=0, **kw)
    env.reset()
    sim, rng, h = env.sim, np.random.default_rng(0), hashlib.sha256()
    hands = [(r, a) for r in env.robots for a in r.arms if isinstance(r.gripper[a], PandaGripperBase)]
    grip = np.zeros(env.action_dim, bool)
    i0 = 0
    for r in env.robots:
        for part, (a, b) in r.composite_controller._action_split_indexes.items():
            if part.endswith("gripper"):
                grip[i0 + a:i0 + b] = True
        i0 += r.action_dim
    track, times, energy = [], [], 0.0
    fn = "step2" if env.lite_physics else "step"
    orig = getattr(sim, fn)

    def stepped(*a, **k):
        orig(*a, **k)
        h.update(np.ascontiguousarray(sim.data.qpos).tobytes()); h.update(np.ascontiguousarray(sim.data.qvel).tobytes())
        times.append(float(sim.data.time))
        track.append([sim.data.qpos[r._ref_gripper_joint_pos_indexes[a]].copy() for r, a in hands])
    setattr(sim, fn, stepped)
    t0 = time.perf_counter()
    for k in range(60):
        act = 0.1 * rng.uniform(-1, 1, env.action_dim)
        act[grip] = 1.0 if 20 <= k < 40 else -1.0
        env.step(act)
    wall = time.perf_counter() - t0
    row = dict(state_hash=h.hexdigest()[:16], franka_hands=len(hands), step_s=round(wall, 3), max_qvel=round(float(np.abs(sim.data.qvel).max()), 2),
               warnings=int(sum(w.number for w in sim.data._data.warning)))
    if hands:
        q, t = np.array(track), np.array(times)
        i = (t > 1.0 + 1e-9) & (t <= 2.0 + 1e-9)
        w = (q[i, :, 0] - q[i, :, 1]) * 1e3
        x, tt = np.abs(w - w[0]), t[i] - 1.0
        row["hands"] = []
        for j in range(len(hands)):
            tr = x[-1, j]
            a, b = int(np.argmax(x[:, j] > .2 * tr)), int(np.argmax(x[:, j] > .8 * tr))
            v = (x[b, j] - x[a, j]) / (tt[b] - tt[a]) if b > a else 0.0
            row["hands"].append(dict(close_start_s=round(float(tt[a] - x[a, j] / v), 3) if v else None, close_mm_s=round(float(v), 1),
                                     width_end_mm=round(float(w[-1, j]), 1), offset_max_mm=round(float(np.abs(q[i, j, 0] + q[i, j, 1]).max() * 500), 3)))
    res[spec] = row
    print(spec, json.dumps(row), flush=True)
    env.close()
json.dump(res, open(out, "w"), indent=1)
