"""restore.py OUT.json [ROBOT ...]: what a stopped arm does when a state is set without a reset (export on PYTHONPATH).
Per robot and seed: 10 zero actions, save state s0, 6 s of random actions (the arm passes a limit), then each way of setting a
state, followed by 1 s of zero actions: largest joint motion (rad), peak speed (rad/s), stopped at the end.
Also the largest |q - q_last - dt*qd| of a stopped arm's joints while nothing sets a state (the detection's noise)."""
import json, logging, sys
import numpy as np, robosuite as suite
from robosuite.controllers import load_composite_controller_config
from robosuite.utils.log_utils import ROBOSUITE_DEFAULT_LOGGER as L
L.setLevel(logging.ERROR)
rows = []
for robot in sys.argv[2:] or ["Panda", "PandaOmron", "XArm7", "IIWA", "Panda:nolite", "Panda:rk4"]:
    name, _, opt = robot.partition(":")
    cfg = load_composite_controller_config(controller="BASIC" if name == "XArm7" else None, robot=name)
    e = suite.make("Lift", robots=name, controller_configs=cfg, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False,
                   ignore_done=True, seed=0, lite_physics=not opt)
    for seed in (3, 4):
        np.random.seed(0); e.reset(); d = e.sim.data; z = np.zeros(e.action_dim); cc = e.robots[0].composite_controller
        if opt == "rk4":
            e.sim.model._model.opt.integrator = 1
        c = cc.part_controllers["right"]; stopped = lambda: bool(getattr(cc, "stopped_qpos", {}))
        for _ in range(10): e.step(z)
        s0 = e.sim.get_state(); rng = np.random.default_rng(seed); low, high = (np.clip(x, -1, 1) for x in e.action_spec)
        acts = [rng.uniform(low, high) for _ in range(6)]
        last, noise, lost, was = [None], [0.0], [0], [False]
        orig = e._pre_action
        def pre(a, policy_step=False):
            orig(a, policy_step)
            if was[0] and last[0] is not None:
                noise[0] = max(noise[0], np.abs(c.joint_pos - last[0] - c.model_timestep * c.joint_vel).max())
            last[0] = c.joint_pos; was[0] = stopped()
        def roll():
            last[0] = None; was[0] = False; e._pre_action = pre; first = None
            for k in range(120):
                e.step(acts[k // 20].copy())
                sq = getattr(cc, "stopped_qpos", {}).get("right")
                if first is None: first = sq
                elif sq is not first: lost[0] += 1
            e._pre_action = orig
        def after():
            q0 = np.array(d.qpos[c.qpos_index]); mv = v = 0.0
            for _ in range(20):
                e.step(z); mv = max(mv, np.abs(d.qpos[c.qpos_index] - q0).max()); v = max(v, np.abs(d.qvel[c.qvel_index]).max())
            return [round(float(mv), 4), round(float(v), 2), stopped()]
        roll(); row = dict(robot=robot, seed=seed, stopped=stopped(), s1=None)
        s1 = e.sim.get_state()
        e.sim.set_state_from_flattened(s0.flatten()); e.sim.forward(); row["flattened"] = after()
        roll(); e.sim.set_state(s0); e.sim.forward(); row["set_state"] = after()
        roll(); s = e.sim.get_state(); s0t = type(s0)(time=s.time, qpos=s0.qpos, qvel=s0.qvel)
        e.sim.set_state(s0t); e.sim.forward(); row["same_time"] = after()
        roll(); d.qpos[c.qpos_index] = s0.qpos[c.qpos_index]; d.qvel[c.qvel_index] = 0; e.sim.forward(); row["qpos_only"] = after()
        e.sim.set_state(s0); e.sim.forward(); e.step(z); e.sim.set_state(s1); e.sim.forward(); row["stopped_state"] = after()
        del row["s1"]; row["noise"] = float(noise[0]); row["stop_changed_in_roll"] = lost[0]
        rows.append(row); print(json.dumps(row), flush=True)
    e.close()
json.dump(rows, open(sys.argv[1], "w"), indent=1)
