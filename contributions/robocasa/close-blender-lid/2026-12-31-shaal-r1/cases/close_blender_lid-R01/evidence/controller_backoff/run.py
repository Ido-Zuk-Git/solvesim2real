"""Scene close_blender_lid: RoboCasa's atomic task CloseBlenderLid, one deterministic episode per seed.

run_episode(seed, on_step=None, model_hook=None, variant=None) builds the benchmark's environment (env.py), drives it with
the reactive controller of controller.py and ends as the benchmark's rollout does: at the first control step at which
_check_success() holds, or at the task's horizon.
"""

from __future__ import annotations

import hashlib

import numpy as np
from controller import PHASES, LidController  # noqa: F401  # PHASES: read by the logger
from env import make_env

ACTION_NAMES = [
    *(f"arm d{a} / 0.05 m (base frame)" for a in "xyz"),
    *(f"arm drot {a} / 0.5 rad (base frame)" for a in "xyz"),
    "gripper (-1 open, +1 close)",
    "base forward",
    "base side",
    "base yaw",
    "torso",
    "base mode (-1: arm)",
]
HORIZON = 900  # control steps of 1/20 s: robocasa/utils/dataset_registry.py, CloseBlenderLid


def run_episode(seed: int, on_step=None, model_hook=None, variant: str | None = None) -> dict:
    return drive(make_env(seed, variant), on_step, model_hook)


def drive(env, on_step=None, model_hook=None, controller=LidController) -> dict:
    sim = env.sim
    lid = env.blender.blender_lid
    lid_body, blender_body = f"{lid.name}_main", f"{env.blender.name}_main"
    env.pjl_key_bodies = [
        lid_body,
        blender_body,
        "gripper0_right_right_gripper",
        "gripper0_right_leftfinger",
        "gripper0_right_rightfinger",
    ]
    if model_hook:
        model_hook(env)
    ctl = controller(env)
    h, n = hashlib.sha256(), 0
    d = sim.data._data

    def record() -> None:
        h.update(d.qpos.tobytes())
        h.update(d.qvel.tobytes())
        h.update(d.act.tobytes())
        if on_step:
            on_step(env, n, ctl.phase)

    record()
    step2 = sim.step2

    def logged_step2() -> None:
        nonlocal n
        step2()
        n += 1
        record()

    sim.step2 = logged_step2
    success, t_phase, max_lift, max_tilt = False, {}, 0.0, 0.0
    lid0 = sim.data.get_body_xpos(lid_body).copy()
    k = 0
    for k in range(1, HORIZON + 1):  # noqa: B007
        action = ctl.act()
        t_phase.setdefault(PHASES[ctl.phase], round(k / env.control_freq, 2))
        env.step(action)
        max_lift = max(max_lift, float(sim.data.get_body_xpos(lid_body)[2] - lid0[2]))
        max_tilt = max(max_tilt, ctl.lid_tilt_deg())
        if env._check_success():
            success = True
            break
        if ctl.finished:
            break
    pos = sim.data.get_body_xpos(lid_body)
    seat = np.asarray(env.blender.get_lid_closed_pos(env))
    return {
        "state_hash": h.hexdigest(),
        "success": int(success),
        "lid_to_seat_mm": float(np.linalg.norm(pos - seat) * 1e3),
        "lid_to_seat_xy_mm": float(np.linalg.norm((pos - seat)[:2]) * 1e3),
        "lid_height_above_seat_mm": float((pos - seat)[2] * 1e3),
        "lid_tilt_deg": ctl.lid_tilt_deg(),
        "max_lift_mm": max_lift * 1e3,
        "max_tilt_deg": max_tilt,
        "attempts": ctl.attempts,
        "end_phase": PHASES[ctl.phase],
        "sim_time_s": k / env.control_freq,
        "control_steps": k,
        "physics_steps": n,
        "layout_id": int(env.layout_id),
        "style_id": int(env.style_id),
        "blender_model": env.blender.file.split("/")[-2],
        "lid_body": lid_body,
        "blender_body": blender_body,
        "robot_yaw_deg": float(np.degrees(env.init_robot_base_ori[2])),
        "phase_start_s": t_phase,
    }
