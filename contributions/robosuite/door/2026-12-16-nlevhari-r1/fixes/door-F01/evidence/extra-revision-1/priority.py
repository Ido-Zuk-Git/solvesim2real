"""Exercise interval conflicts on actual Lift motors with independently calibrated gravity."""

import json
import os
import sys
from pathlib import Path

import mujoco
import numpy as np

import robosuite
from robosuite.controllers import load_composite_controller_config

assert Path(robosuite.__file__).resolve().parents[1] == Path(os.environ["PYTHONPATH"]).resolve()


def expected_command(previous, radius, holding, low, high, request):
    """Select the feasible interval, then choose the command nearest the request."""
    motor_low, motor_high = low - holding, high - holding
    rate_low, rate_high = previous - radius, previous + radius
    if rate_low > motor_high:
        return motor_high
    if rate_high < motor_low:
        return motor_low
    feasible_low, feasible_high = max(motor_low, rate_low), min(motor_high, rate_high)
    if feasible_low > high:
        return feasible_low
    if feasible_high < low:
        return feasible_high
    return np.clip(request - holding, max(feasible_low, low), min(feasible_high, high))


def exercise(sign):
    config = load_composite_controller_config(robot="Panda")
    config["body_parts"]["right"]["type"] = "JOINT_TORQUE"
    env = robosuite.make(
        "Lift", robots="Panda", controller_configs=config, seed=3, hard_reset=False,
        initialization_noise=None, has_offscreen_renderer=False, use_camera_obs=False,
    )
    try:
        env.reset()
        robot = env.robots[0]
        model, data = env.sim.model._model, env.sim.data._data
        controller = robot.part_controllers["right"]
        static = mujoco.MjData(model)
        dof = model.jnt_dofadr[robot.arm_joint_indexes[1]]
        actuator = robot._ref_arm_joint_actuator_indexes[1]
        low, high = model.actuator_ctrlrange[actuator]
        assert np.array_equal([low, high], [-87, 87])
        pose = data.qpos.copy()
        static.qpos[:] = pose
        mujoco.mj_forward(model, static)
        standard_holding = static.qfrc_bias[dof]
        dt = model.opt.timestep
        previous = 0.0
        held = 0.0
        rows = {}

        def sample(label, target_holding, request, enabled=True, first=False):
            nonlocal previous, held
            data.qpos[:] = pose
            data.qvel[:] = 0
            model.opt.gravity[:] = [0, 0, -9.81 * target_holding / standard_holding]
            mujoco.mj_forward(model, static)
            holding = static.qfrc_bias[dof]
            np.testing.assert_allclose(holding, target_holding, atol=1e-12, rtol=0)
            assert bool(first) == (data.time == 0)
            radius = 0 if first else 999.999 * dt
            robot.enable_parts(right=enabled)
            requested = np.zeros(7)
            requested[1] = request
            controller.run_controller = lambda: requested
            env.sim.step1()
            robot.control(np.zeros(robot.action_dim))
            env.sim.step2()
            motor = data.qfrc_actuator[dof]
            command = motor - holding
            assert low <= motor <= high
            assert motor == data.ctrl[actuator]
            if enabled:
                reference = expected_command(previous, radius, holding, low, high, request)
                np.testing.assert_allclose(command, reference, atol=1e-11, rtol=0)
            else:
                assert motor == held
            row = dict(motor=motor, gravity=holding, command=command, rate=abs(command - previous) / dt)
            if label:
                rows[label] = row
            previous, held = command, motor
            return row

        def reset():
            nonlocal previous, held
            model.opt.gravity[:] = [0, 0, -9.81]
            env.reset()
            previous, held = 0.0, 0.0

        assert abs(sample("initial", -sign * 10, sign * 150, first=True)["command"]) < 1e-11
        for i in range(44):
            sample("saturated" if i == 43 else None, -sign * 7, sign * 150)
        np.testing.assert_allclose(previous, sign * 87, atol=1e-11, rtol=0)
        for i in range(1, 6):
            sample("end_of_hold" if i == 5 else None, -sign * (7 + 0.7 * i), 0, enabled=False)
        assert abs(previous) - high > 1000 * dt
        resume = sample("resume", -sign * 11.25, 0)
        assert sign * resume["command"] > high and resume["rate"] < 1000
        assert abs(sample("recovery", -sign * 11.25, 0)["command"]) < high
        assert sign * previous - 1000 * dt > high - 20
        infeasible = sample("motor_capacity_conflict", sign * 20, 0)
        assert infeasible["motor"] == sign * high and infeasible["rate"] > 1000
        jump = sample("gravity_jump_while_disabled", sign * 25, 0, enabled=False)
        assert jump["motor"] == infeasible["motor"] and jump["rate"] > 1000
        assert sample("resume_after_jump", sign * 24, 0)["rate"] < 1000
        reset()
        assert sample("infeasible_startup", sign * 100, 0, first=True)["motor"] == sign * high
        reset()
        assert sample("disabled_at_startup", -sign * 10, 0, enabled=False, first=True)["motor"] == 0
        assert sample("enabled_after_startup_hold", -sign * 10, -sign * 10)["rate"] < 1000
        return dict(sign=sign, standard_holding=standard_holding, timestep=dt, **rows)
    finally:
        env.close()


print(json.dumps(exercise(int(sys.argv[1])), indent=2))
