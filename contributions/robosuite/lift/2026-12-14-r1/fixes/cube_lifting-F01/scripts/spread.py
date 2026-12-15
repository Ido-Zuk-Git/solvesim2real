"""One run of a robosuite environment, for the generality (F1) and cost (F2) spread of fix cube_lifting-F01.

Run with the export of the version to test first on the path (README "Your own scripts"):
  PYTHONPATH=<export> SIM_ROOT_ROBOSUITE=<export> MUJOCO_GL=disabled pjl/capped.sh $PY spread.py --env Lift ... --out X.json

Modes
  grasp   scripted pick: move the grip site above the object (offset --offset m horizontally, perpendicular to the
          closing direction, so that gravity loads the grasp with a moment), descend, close for 1.5 s, lift 0.15 m
          (2.5 s), then hold the arm still for --hold s. Reports the object's rotation and displacement relative to
          the grip site over the hold, the object's height gain, and whether it was lifted.
  random  a seeded sequence of --steps small random actions (no scripted grasp).
Always reports: a sha256 over (qpos, qvel) after every env.step, the wall time of the stepping loop, the wall time
of the whole process (from interpreter start), peak RSS of the process, and, with --diag, the number of env.step
calls in which ManipulationEnv._object_held() was true (only exists with the fix; not used in timed runs).
"""
import argparse
import hashlib
import json
import os
import resource
import time

T_START = time.time()

import numpy as np  # noqa: E402


def quat2mat(q):  # (x, y, z, w) robosuite convention
    x, y, z, w = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def angle(Ra, Rb):
    return float(np.degrees(np.arccos(np.clip((np.trace(Ra.T @ Rb) - 1) / 2, -1, 1))))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--env", default="Lift")
    p.add_argument("--robots", default="Panda")
    p.add_argument("--gripper", default="default")
    p.add_argument("--mode", choices=["grasp", "random"], default="grasp")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--hold", type=float, default=5.0)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--offset", type=float, default=0.01)
    p.add_argument("--depth", type=float, default=0.0, help="grip site height above the object's center when closing")
    p.add_argument("--object", default=None, help="body name of the object to pick (default: env-specific)")
    p.add_argument("--env-kw", default="{}", help="extra env kwargs as JSON")
    p.add_argument("--diag", action="store_true")
    p.add_argument(
        "--diag-static",
        action="store_true",
        help="also count env.steps in which a static body (body_weldid 0) touches both finger sides of a gripper",
    )
    p.add_argument("--out", required=True)
    a = p.parse_args()

    import robosuite as suite

    robots = a.robots.split(",")
    kw = dict(
        robots=robots if len(robots) > 1 else robots[0],
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        seed=a.seed,
    )
    if a.gripper != "default":
        kw["gripper_types"] = a.gripper
    kw.update(json.loads(a.env_kw))
    np.random.seed(a.seed)
    env = suite.make(a.env, **kw)
    env.reset()
    sim, m, d = env.sim, env.sim.model._model, env.sim.data._data
    h = hashlib.sha256()
    n_grasp = 0
    nsteps = 0
    log = {}

    n_static = 0

    def static_pinched():
        # the fix's condition with the static bodies instead of the movable ones (needs the final fix's lookup tables)
        if getattr(env, "_finger_side", None) is None or d.ncon == 0:
            return False
        g = np.array([[d.contact[i].geom1, d.contact[i].geom2] for i in range(d.ncon)])
        sides = env._finger_side[g]
        bodies = m.geom_bodyid[g[:, ::-1]]
        touching = (sides > 0) & (m.body_weldid[bodies] == 0)
        touches = set(zip(bodies[touching].tolist(), sides[touching].tolist()))
        return any(sd % 2 == 1 and (b, sd + 1) in touches for b, sd in touches)

    def step(action):
        nonlocal n_grasp, nsteps, n_static
        if a.diag and hasattr(env, "_object_held") and env._object_held():
            n_grasp += 1
        if a.diag_static and static_pinched():
            n_static += 1
        env.step(action)
        nsteps += 1
        h.update(d.qpos.tobytes())
        h.update(d.qvel.tobytes())

    t0 = time.time()
    if a.mode == "random":
        rng = np.random.default_rng(a.seed)
        low, high = env.action_spec
        for _ in range(a.steps):
            step(0.3 * rng.uniform(low, high))
    else:
        robot = env.robots[0]
        arm = robot.arms[0]
        gripper = robot.gripper[arm]
        gdof = gripper.dof
        adim = env.action_dim
        site = robot.eef_site_id[arm]
        obj_name = a.object or {"Lift": env.cube.root_body if a.env == "Lift" else None}.get(a.env)
        if obj_name is None:
            obj_name = {"Stack": lambda: env.cubeA.root_body, "PickPlaceCan": lambda: env.objects[3].root_body}[a.env]()
        ob = sim.model.body_name2id(obj_name)
        try:  # closing direction from the finger pads; else the grip site's y axis (stale pad names)
            gl = sim.model.geom_name2id(gripper.important_geoms["left_fingerpad"][0])
            gr = sim.model.geom_name2id(gripper.important_geoms["right_fingerpad"][0])
            close_dir = d.geom_xpos[gr] - d.geom_xpos[gl]
        except (ValueError, IndexError, KeyError):
            close_dir = d.site_xmat[site].reshape(3, 3)[:, 1].copy()
        close_dir[2] = 0
        close_dir /= np.linalg.norm(close_dir)
        perp = np.array([-close_dir[1], close_dir[0], 0.0])
        obj0 = d.xpos[ob].copy()
        target_xy = obj0[:2] + a.offset * perp[:2]

        def act(target, grip):
            u = np.zeros(adim)
            u[:3] = np.clip((target - d.site_xpos[site]) * 20.0, -1, 1)
            u[adim - gdof :] = grip
            return u

        hz = int(env.control_freq)
        above = np.r_[target_xy, obj0[2] + 0.10]
        for _ in range(int(2.0 * hz)):
            step(act(above, -1))
        at = np.r_[target_xy, obj0[2] + a.depth]
        for _ in range(int(2.0 * hz)):
            step(act(at, -1))
        for _ in range(int(1.5 * hz)):
            step(act(at, 1))
        up = np.r_[target_xy, obj0[2] + a.depth + 0.15]
        for _ in range(int(2.5 * hz)):
            step(act(up, 1))

        def rel():
            Rs = d.site_xmat[site].reshape(3, 3)
            return Rs.T @ d.xmat[ob].reshape(3, 3), Rs.T @ (d.xpos[ob] - d.site_xpos[site])

        R0, p0 = rel()
        t_hold = time.time()
        for _ in range(int(a.hold * hz)):
            step(act(up, 1))
        R1, p1 = rel()
        log.update(
            object=obj_name,
            hold_rot_rel_grip_deg=angle(R0, R1),
            hold_disp_rel_grip_mm=float(np.linalg.norm(p1 - p0) * 1000),
            hold_rate_deg_s=angle(R0, R1) / a.hold,
            height_gain_mm=float((d.xpos[ob][2] - obj0[2]) * 1000),
            lifted=bool(d.xpos[ob][2] - obj0[2] > 0.05),
            hold_loop_s=time.time() - t_hold,
        )
    loop_s = time.time() - t0
    log.update(
        env=a.env,
        robots=a.robots,
        offset=a.offset if a.mode == "grasp" else None,
        depth=a.depth if a.mode == "grasp" else None,
        gripper=a.gripper,
        mode=a.mode,
        seed=a.seed,
        n_env_steps=nsteps,
        n_steps_grasp=n_grasp if a.diag else None,
        n_steps_static_pinched=n_static if a.diag_static else None,
        state_hash=h.hexdigest(),
        loop_s=loop_s,
        process_s=time.time() - T_START,
        peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
        noslip_after=int(m.opt.noslip_iterations),
        robosuite=os.path.dirname(suite.__file__),
    )
    json.dump(log, open(a.out, "w"))
    print(json.dumps(log))


if __name__ == "__main__":
    main()
