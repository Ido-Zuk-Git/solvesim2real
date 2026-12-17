"""One robosuite environment episode with a smooth, seeded action sequence; prints one JSON line.

Run with the simulator of an export on PYTHONPATH (README "Your own scripts"):
    PYTHONPATH=<export> $PY envs.py ENV ROBOT CONTROLLER SEED STEPS

ENV: a robosuite environment name (Lift, Stack, PickPlace, NutAssembly, Door, Wipe, TwoArmLift, ...).
ROBOT: robot name, or two names joined by '+' for two-arm environments; 'Name@Gripper' sets the gripper.
CONTROLLER: 'default' (the robot's default composite controller) or a part controller name
(OSC_POSE, OSC_POSITION, JOINT_POSITION, JOINT_VELOCITY, JOINT_TORQUE, IK_POSE) for every arm.

Output: wall_s (whole process: import, model build, episode), sim_s (episode only), peak_rss_mb,
state_hash (sha256 over qpos, qvel after every control step), MuJoCo warnings, NaNs, the largest
robot joint acceleration, the steps where any robot actuator force sits at its control range,
the largest fluid (passive) force on a robot dof, max kinetic energy, the summed reward and success.
"""
import time

T0 = time.perf_counter()

import hashlib  # noqa: E402
import json  # noqa: E402
import resource  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402


def main(env_name, robots, controller, seed, steps):
    import mujoco

    import robosuite as suite
    from robosuite.controllers import load_part_controller_config

    robots = robots.split("+")
    grippers = [r.split("@")[1] if "@" in r else "default" for r in robots]
    robots = [r.split("@")[0] for r in robots]
    kw = dict(
        robots=robots if len(robots) > 1 else robots[0],
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        horizon=steps + 10,
        reward_shaping=True,
        seed=seed,
    )
    if any(g != "default" for g in grippers):
        kw["gripper_types"] = grippers if len(grippers) > 1 else grippers[0]
    if controller != "default":
        from robosuite.controllers.composite.composite_controller_factory import refactor_composite_controller_config

        kw["controller_configs"] = refactor_composite_controller_config(
            load_part_controller_config(default_controller=controller), robots[0], ["right"]
        )
    if env_name.startswith("TwoArm"):
        kw["env_configuration"] = "parallel" if len(robots) == 2 else "single-robot"
    env = suite.make(env_name, **kw)
    np.random.seed(seed)
    env.reset()
    sim = env.sim
    m, d = sim.model._model, sim.data._data
    low, high = env.action_spec
    rng = np.random.default_rng(seed)
    # smooth action: sum of 3 random sinusoids per dimension (amplitudes 0.1-0.3 of the range half-width each)
    n = low.shape[0]
    freq = rng.uniform(0.05, 0.6, size=(3, n))
    phase = rng.uniform(0, 2 * np.pi, size=(3, n))
    amp = rng.uniform(0.1, 0.3, size=(3, n))
    centre, half = (high + low) / 2, (high - low) / 2
    # robot dofs and actuators
    rdofs, racts = [], []
    for r in env.robots:
        for j in r.robot_joints:
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)
            rdofs.append(int(m.jnt_dofadr[jid]))
        for a in r.robot_model.actuators:
            racts.append(mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a))
    rdofs, racts = np.array(rdofs), np.array([a for a in racts if a >= 0])
    h = hashlib.sha256()
    max_qacc = max_fluid = max_ke = 0.0
    at_limit = 0
    reward = 0.0
    nan = False
    success_any = False
    t1 = time.perf_counter()
    for k in range(steps):
        t = k * env.control_timestep
        a = centre + half * np.clip((amp * np.sin(2 * np.pi * freq * t + phase)).sum(0), -1, 1)
        _, rew, _, _ = env.step(a)
        reward += float(rew)
        h.update(d.qpos.tobytes())
        h.update(d.qvel.tobytes())
        if not np.all(np.isfinite(d.qpos)):
            nan = True
            break
        max_qacc = max(max_qacc, float(np.abs(d.qacc[rdofs]).max()))
        max_fluid = max(max_fluid, float(np.abs(d.qfrc_fluid[rdofs]).max()))
        mujoco.mj_energyVel(m, d)
        max_ke = max(max_ke, float(d.energy[1]))
        if len(racts):
            rng_ = m.actuator_ctrlrange[racts]
            lim = m.actuator_ctrllimited[racts].astype(bool)
            c = d.ctrl[racts]
            at_limit += int(np.any(lim & ((c <= rng_[:, 0] + 1e-9) | (c >= rng_[:, 1] - 1e-9))))
        try:
            success_any = success_any or bool(env._check_success())
        except Exception:
            pass
    sim_s = time.perf_counter() - t1
    warnings = {mujoco.mjtWarning(i).name: int(d.warning[i].number) for i in range(len(d.warning)) if d.warning[i].number}
    out = dict(
        env=env_name,
        robots=sys.argv[2],
        controller=controller,
        seed=seed,
        steps=steps,
        state_hash=h.hexdigest(),
        nan=nan,
        warnings=warnings,
        max_robot_qacc=max_qacc,
        max_robot_fluid=max_fluid,
        max_kinetic_energy=max_ke,
        steps_ctrl_at_limit=at_limit,
        reward=reward,
        success_any=success_any,
        sim_s=sim_s,
        robot_armature=[float(x) for x in m.dof_armature[rdofs]],
        file=suite.__file__,
    )
    env.close()
    out["wall_s"] = time.perf_counter() - T0
    out["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
