"""envs.py ENV ROBOT SEEDS [--tors T,T,...] [--impratio R] [--no-twist] [--out OUT.jsonl] : episodes of a robosuite environment, on the robosuite that PYTHONPATH names.
SEEDS: 3 or 0-11.  --tors: instead of the values of the models, these torsional coefficients (m) on the objects and pads that have one above 0.01 m.

--no-twist: without the outside torque, whose length depends on the grip; for timing, so that both sides run the same number of steps.

ENV with an object (table OBJ): the object is put under the open gripper with its narrow side between the fingers, off its
centre by up to 10 mm, turned by up to 6 deg and gripped up to 4 mm higher or lower, all drawn from the seed; the arm goes down, closes, lifts 0.1 m
and holds for 1 s; then an outside torque about the closing axis rises until the object has turned 5 deg in the grip.
Any other ENV: seeded random actions.
Prints one JSON line per episode: wall_s (the control loop alone), peak_rss_mb, state_hash (qpos and qvel at every control step), lifted_mm,
hold_turn_deg (turn in the grip from closing to the end of the hold), late_turn_deg (its last 0.5 s), twist_Nm (torque at 5 deg), N (mean normal force per
pad side), warnings, max_speed, offset_error_mm (pads against the intended place on the object, before closing), palm_N (largest force of the palm on anything while the fingers close: above 0 the grasp was too deep).
"""
import argparse
import hashlib, json, logging, resource, sys, time
import mujoco, numpy as np, robosuite as rs
logging.disable(logging.CRITICAL)
OBJ = {"Lift": "cube_main", "Stack": "cubeA_main", "PickPlaceCan": "Can_main", "PickPlaceMilk": "Milk_main", "PickPlaceBread": "Bread_main",
       "PickPlaceCereal": "Cereal_main", "NutAssemblyRound": "RoundNut_main", "NutAssemblySquare": "SquareNut_main", "ToolHang": "tool_root"}
ap = argparse.ArgumentParser(); [ap.add_argument(x) for x in ("env", "robot", "seeds")]; ap.add_argument("--tors", default=""); ap.add_argument("--out"); ap.add_argument("--impratio", type=float); ap.add_argument("--no-twist", action="store_true")
args = ap.parse_args(); name, robot = args.env, args.robot


def episode(seed, tors):
    np.random.seed(seed)
    env = rs.make(name, robots=[robot] * 2 if name.startswith("TwoArm") else robot, has_renderer=False, has_offscreen_renderer=False,
                  use_camera_obs=False, ignore_done=True, control_freq=20, seed=seed)
    env.reset(); m, d = env.sim.model._model, env.sim.data._data
    if tors is not None: m.geom_friction[m.geom_friction[:, 1] > 0.0101, 1] = tors
    if args.impratio: m.opt.impratio = args.impratio
    rng, H, speed, tick = np.random.default_rng(seed), hashlib.sha256(), 0.0, 0.0
    zero = np.zeros(env.action_dim)
    env.step(zero)                                    # compiles the numba functions, not timed

    def step(a):
        nonlocal speed, tick
        t0 = time.perf_counter(); env.step(a); tick += time.perf_counter() - t0
        H.update(d.qpos.tobytes() + d.qvel.tobytes()); speed = max(speed, float(np.abs(d.qvel).max()))


    res = {}
    if name in OBJ:
        b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, OBJ[name])
        r = env.robots[0]; site = r.eef_site_id["right"]; grip = lambda: d.site_xpos[site].copy()
        sub = [i for i in range(m.nbody) if m.body_rootid[i] == m.body_rootid[b]]
        geoms = [i for i in range(m.ngeom) if m.geom_bodyid[i] in sub and (m.geom_contype[i] or m.geom_conaffinity[i])]
        q = m.jnt_qposadr[m.body_jntadr[b]]
        # finger axis: from one finger body to the other(s), horizontal
        gg = r.gripper["right"].important_geoms; ids = lambda k: [m.geom(n).id for n in gg[k]]
        L, Rr = ids("left_fingerpad"), ids("right_fingerpad")
        ax = d.geom_xpos[Rr].mean(0) - d.geom_xpos[L].mean(0); ax[2] = 0; ax /= np.linalg.norm(ax); along = np.cross([0, 0, 1.0], ax)
        # extent of the object in its own axes
        d.qpos[q + 3:q + 7] = [1, 0, 0, 0]; mujoco.mj_kinematics(m, d); o = d.xpos[b].copy()
        pts = []
        for i in geoms:
            c, h = m.geom_aabb[i, :3], m.geom_aabb[i, 3:]
            pts += [d.geom_xpos[i] + d.geom_xmat[i].reshape(3, 3) @ (c + h * s) - o for s in np.array(np.meshgrid([-1, 1], [-1, 1], [-1, 1])).reshape(3, -1).T]
        lo, hi = np.min(pts, 0), np.max(pts, 0); size = hi - lo
        if "Nut" in name:                              # by the handle, whose long axis is x
            hs = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, OBJ[name].replace("_main", "_handle_site")); p = d.site_xpos[hs] - o; narrow = 1
        else:
            narrow = 0 if size[0] < size[1] - 1e-4 else 1; p = (lo + hi) / 2
            p[1 - narrow] += 0.0 if "Can" in name else rng.uniform(-1, 1) * min(0.010, size[1 - narrow] / 6)
        yaw = np.arctan2(ax[1], ax[0]) - (np.pi / 2 if narrow else 0) + np.radians(rng.uniform(-6, 6))
        Rz = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
        g0 = grip(); z0 = float(env.sim.data.body_xpos[b][2]) if "Nut" not in name else None
        table = 0.8 if name in ("Lift", "Stack", "ToolHang") else 0.82      # top of the table, or of the floor of the bin
        pos = np.r_[g0[:2], table + 0.002] - Rz @ np.r_[p[:2], 0]; pos[2] -= lo[2]
        d.qpos[q:q + 3] = pos; d.qpos[q + 3:q + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        d.qvel[m.body_dofadr[b]:m.body_dofadr[b] + 6] = 0; env.sim.forward()
        top = pos[2] + hi[2]; mid = pos[2] + p[2]; goal = np.r_[g0[:2], max(mid + (0.005 if "Nut" in name else 0), top - 0.012)]; goal[2] += rng.uniform(-0.004, 0.004) if "Nut" not in name else rng.uniform(0, 0.004)

        def go(target, n, close):
            for _ in range(n):
                a = zero.copy(); a[:3] = np.clip((target - grip()) / 0.05 * 2, -1, 1); a[6:] = 1 if close else -1; step(a)

        def rel():                                    # object's rotation in the hand
            h = d.site_xmat[site].reshape(3, 3); return h.T @ d.xmat[b].reshape(3, 3)

        def turn(A, B):
            D = B @ A.T; v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / 2
            return float(np.degrees(np.arctan2(v @ (d.site_xmat[site].reshape(3, 3).T @ ax), (np.trace(D) - 1) / 2)))
        go(goal, 50, False)
        pads = np.mean([d.geom_xpos[i] for i in L + Rr], 0); off = d.xmat[b].reshape(3, 3).T @ (pads - d.xpos[b]) - p
        res["offset_error_mm"] = round(1e3 * float(np.hypot(*off[:2])), 1)      # pads against where they were meant to be on the object
        f, palm = np.zeros(6), 0.0                    # does the palm press on the object before the lift?
        for _ in range(20):
            go(goal, 1, True); P = 0.0
            for k in range(d.ncon):
                c = d.contact[k]
                if "hand_collision" in m.geom(c.geom1).name + m.geom(c.geom2).name: mujoco.mj_contactForce(m, d, k, f); P += f[0]
            palm = max(palm, P)
        res["palm_N"] = round(palm, 1)
        z1 = d.xpos[b][2]; A = rel(); up = goal + [0, 0, 0.1]
        go(up, 40, True); late = rel(); go(up, 10, True)
        res["lifted_mm"] = round(1e3 * (d.xpos[b][2] - z1), 1); res["hold_turn_deg"] = round(turn(A, rel()), 2); res["late_turn_deg"] = round(turn(late, rel()), 2); held = res["lifted_mm"] > 50
        f, N, gb = np.zeros(6), 0.0, set(geoms)
        for k in range(d.ncon):
            c = d.contact[k]
            if (c.geom1 in gb) != (c.geom2 in gb): mujoco.mj_contactForce(m, d, k, f); N += f[0]
        res["N"] = round(N / 2, 2); res["mass_g"] = round(1e3 * float(m.body_subtreemass[b]), 1); res["narrow_mm"] = round(1e3 * float(size[narrow]), 1)
        if held and not args.no_twist:
            B, T, hit = rel(), 0.0, None
            for k in range(160):
                T = 0.02 * 1.035 ** k; d.xfrc_applied[b, 3:] = T * ax; go(up, 1, True)
                if abs(turn(B, rel())) > 5: hit = T; break
            d.xfrc_applied[b, 3:] = 0; res["twist_Nm"] = round(hit, 3) if hit else f"> {T:.2f}"
    else:
        for i in range(150):
            step(rng.uniform(-1, 1, env.action_dim) * np.r_[np.full(env.action_dim - 1, 0.5), 1])
    out = {"env": name, "robot": robot, "seed": seed, "wall_s": tick, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == "darwin" else 1 << 10),
           "state_hash": H.hexdigest()[:16], **res, "max_speed": round(speed, 2), "warnings": int(sum(w.number for w in d.warning)), "robosuite": rs.__file__}
    if tors is not None: out["tors"] = tors
    if args.out: open(args.out, "a").write(json.dumps(out) + "\n")
    print(json.dumps(out), flush=True); env.close()


lo_, _, hi_ = args.seeds.partition("-")
for t_ in [float(x) for x in args.tors.split(",") if x] or [None]:
    for s_ in range(int(lo_), int(hi_ or lo_) + 1): episode(s_, t_)
