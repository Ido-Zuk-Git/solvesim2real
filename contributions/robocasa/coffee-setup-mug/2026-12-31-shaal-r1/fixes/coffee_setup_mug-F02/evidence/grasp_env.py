"""grasp_env.py ENV ROBOT SEED OUT.json: a fixed-length episode of a robosuite task (20 Hz, default controller), for the robosuite on PYTHONPATH.
For a task in TASKS: a script moves the open gripper over the object, turns it, descends, closes, lifts 0.15 m, holds 2 s and opens. Any other task: seeded
random arm actions, every gripper closing and opening each second. Prints one JSON line: wall_s of the stepping, steps, state_hash, solver warnings, and for a
grasp: lifted, squeeze on each side, deepest contact, and how far the object moved and turned in the hand during the 2 s of holding."""
import contextlib, hashlib, json, resource, sys, time
import numpy as np
with contextlib.redirect_stdout(sys.stderr):
    import mujoco, robosuite

    name, robot, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); two = name.startswith("TwoArm"); np.random.seed(seed)
    env = robosuite.make(name, robots=[robot] * 2 if two and robot != "Baxter" else robot, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, control_freq=20, seed=seed)
    env.reset()
# object body, grasp site (or None: the body), body axis along which the fingers close, height offset (m)
TASKS = {"Lift": ("cube_main", None, 0, 0), "Stack": ("cubeA_main", None, 0, 0), "PickPlaceCan": ("Can_main", None, 0, 0), "PickPlaceMilk": ("Milk_main", None, 0, 0.02), "PickPlaceBread": ("Bread_main", None, 1, 0),
    "PickPlaceCereal": ("Cereal_main", None, 1, 0.03), "NutAssemblySquare": ("SquareNut_main", "SquareNut_handle_site", 1, 0), "NutAssemblyRound": ("RoundNut_main", "RoundNut_handle_site", 1, 0)}
m, d = env.sim.model._model, env.sim.data._data; h = hashlib.sha256(); wall = 0.0; rng = np.random.default_rng(seed); lo, hi = env.action_spec; rec = []; grips = {}
r0 = env.robots[0]
if name in TASKS:
    body, site, ax, dz = TASKS[name]; b = m.body(body).id; sub = {i for i in range(m.nbody) if m.body_rootid[i] == m.body_rootid[b]}; g = r0.gripper["right"]; eef = r0.eef_site_id["right"]
    side = [{m.geom(x).id for k, v in g.important_geoms.items() if k.startswith(s) for x in v} for s in ("left", "right")]


def step(a):
    global wall
    t0 = time.monotonic(); env.step(a); wall += time.monotonic() - t0; h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes())


def goto(target, grip, n, log=False, yaw=True):
    for _ in range(n):
        a = np.zeros(env.action_dim); a[-1] = grip; a[:3] = np.clip((target - d.site_xpos[eef]) * 15, -1, 1)
        if yaw:
            pads = [np.mean([d.geom_xpos[i] for i in s], 0) for s in side]; c = pads[1] - pads[0]; o = d.xmat[b].reshape(3, 3)[:, ax]
            e = np.arctan2(o[1], o[0]) - np.arctan2(c[1], c[0]); e = (e + np.pi / 2) % np.pi - np.pi / 2; a[5] = np.clip(e * 3, -1, 1)
        step(a)
        if log:
            N = [0.0, 0.0]; deep = 0.0; f = np.zeros(6)
            for c in range(d.ncon):
                p = d.contact[c].geom; q = [m.geom_bodyid[p[0]] in sub, m.geom_bodyid[p[1]] in sub]
                if q[0] != q[1]:
                    o = p[1] if q[0] else p[0]
                    for s in (0, 1):
                        if o in side[s]: mujoco.mj_contactForce(m, d, c, f); N[s] += f[0]; deep = min(deep, d.contact[c].dist)
            R = d.site_xmat[eef].reshape(3, 3); rec.append([*N, deep, *(R.T @ (d.xpos[b] - d.site_xpos[eef])), *(R.T @ d.xmat[b].reshape(3, 3)).ravel(), d.xpos[b][2]])


out = {}
if name in TASKS:
    for _ in range(10): step(np.r_[np.zeros(env.action_dim - 1), -1])
    p = (d.site_xpos[m.site(site).id] if site else d.xpos[b]).copy() + [0, 0, dz]; z0 = d.xpos[b][2]
    goto(p + [0, 0, .12], -1, 50); goto(p, -1, 30); goto(p, 1, 24, yaw=False); goto(p + [0, 0, .15], 1, 30, yaw=False); goto(p + [0, 0, .15], 1, 40, True, False); goto(p + [0, 0, .15], -1, 15, yaw=False)
    A = np.array(rec); R0, R1 = A[0, 6:15].reshape(3, 3), A[-1, 6:15].reshape(3, 3)
    out = dict(lifted=bool(A[:, 15].min() - z0 > .08), squeeze_N=[round(v, 1) for v in np.median(A[:, :2], 0)], deepest_mm=round(-1e3 * A[:, 2].min(), 2),
        moved_in_hand_mm=round(1e3 * np.linalg.norm(A[-1, 3:6] - A[0, 3:6]), 2), turned_in_hand_deg=round(float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1)))), 2), released=bool(d.xpos[b][2] - z0 < .1))
else:
    idx = [i for i in range(env.action_dim)]; off = 0; gi = []
    for r in env.robots:
        for arm in r.arms:
            if r.gripper[arm].dof: k = r.composite_controller._action_split_indexes[f"{arm}_gripper"]; gi += list(range(off + k[0], off + k[1]))
        off += r.action_dim
    for t in range(200): a = 0.2 * rng.uniform(lo, hi); a[gi] = 1 if (t // 20) % 2 == 0 else -1; step(a)
res = dict(env=name, robot=robot, seed=seed, wall_s=wall, steps=int(round(d.time / m.opt.timestep)), state_hash=h.hexdigest(), peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20,
    warnings=int(sum(w.number for w in d.warning)), finite=bool(np.isfinite(d.qpos).all()), robosuite=robosuite.__file__, **out)
json.dump(res, open(sys.argv[4], "w"), indent=1); print(json.dumps(res))
