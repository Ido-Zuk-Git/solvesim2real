"""survey.py OUT_DIR PART PARTS: robosuite's own environments, robots and arm controllers, with the export on PYTHONPATH.
Saves per case the state at every physics step and the step at which an arm joint is first outside its range."""
import logging, os, sys, time
import numpy as np
import robosuite as suite
from robosuite.controllers import load_composite_controller_config, load_part_controller_config
from robosuite.utils.log_utils import ROBOSUITE_DEFAULT_LOGGER as L

L.setLevel(logging.ERROR)
out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(out, exist_ok=True)
P = "Panda"
CASES = [(e, P, None, pol, True) for e in ("Door", "Lift", "NutAssembly", "PickPlace", "Stack", "ToolHang", "Wipe") for pol in ("hold", "noise")]
CASES += [("Lift", r, None, "hold", True) for r in ("PandaOmron", "PandaDexRH", "PandaDexLH", "XArm7", "IIWA", "Sawyer", "UR5e", "Kinova3", "Jaco", "Baxter", "Tiago", "GR1FixedLowerBody", "SpotWithArm")]
CASES += [("Lift", P, c, "hold", True) for c in ("OSC_POSITION", "IK_POSE", "JOINT_POSITION", "JOINT_VELOCITY", "JOINT_TORQUE")]
CASES += [("Lift", "PandaOmron", "WHOLE_BODY_IK", "hold", True), ("Lift", P, None, "hold", False)]
CASES += [("TwoArmLift", (P, P), None, "hold", True), ("TwoArmHandover", (P, "Sawyer"), None, "hold", True), ("TwoArmPegInHole", ("IIWA", "IIWA"), None, "hold", True)]


def config(robot, ctl):
    if ctl == "WHOLE_BODY_IK":
        return load_composite_controller_config(controller=ctl, robot=robot)
    name = "BASIC" if robot in ("XArm7", "PandaDexLH") or ctl else None
    cfg = load_composite_controller_config(controller=name, robot=robot)
    if ctl:
        arm = cfg["body_parts"]["right"]
        grip = arm.get("gripper")
        cfg["body_parts"]["right"] = {**load_part_controller_config(default_controller=ctl), "gripper": grip}
    return cfg


for n, (e, robot, ctl, pol, lite) in enumerate(CASES):
    if n % parts != part:
        continue
    names = robot if isinstance(robot, tuple) else (robot,)
    label = f"{n:02d}_{e}_{'+'.join(names)}_{ctl or 'default'}_{pol}{'' if lite else '_nolite'}"
    try:
        cfgs = [config(r, ctl) for r in names]
        env = suite.make(e, robots=list(names) if len(names) > 1 else names[0], controller_configs=cfgs if len(names) > 1 else cfgs[0],
                         has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0, lite_physics=lite)
        np.random.seed(0)
        env.reset()
        m, d = env.sim.model, env.sim.data
        jid = np.concatenate([[m.joint_name2id(j) for j in r.robot_model.arm_joints] for r in env.robots]).astype(int)
        jid = jid[m.jnt_limited[jid] == 1]
        adr, lo, hi = m.jnt_qposadr[jid], m.jnt_range[jid, 0], m.jnt_range[jid, 1]
        Q, V = [], []
        name = "step1" if lite else "forward"
        orig = env._pre_action
        def pre(a, policy_step=False):
            Q.append(np.array(d.qpos)); V.append(np.array(d.qvel)); orig(a, policy_step)
        env._pre_action = pre
        rng = np.random.default_rng(1)
        low, high = (np.clip(x, -1, 1) for x in env.action_spec)
        t0 = time.time()
        for k in range(100):
            if pol == "noise" or k % 25 == 0:
                a = rng.uniform(low, high)
                if pol == "hold":
                    a = np.sign(a) * np.maximum(np.abs(a), 0.6)
            env.step(a.copy())
        Q, V = np.array(Q), np.array(V)
        past = (Q[:, adr] < lo) | (Q[:, adr] > hi)
        first = int(past.any(1).argmax()) if past.any() else -1
        stops = [bool(getattr(r.robot_model, "stops_at_joint_limits", False)) for r in env.robots]
        np.savez(f"{out}/{label}.npz", Q=Q, V=V, adr=adr, past=past, first=first, stops=stops, wall=time.time() - t0,
                 names=[m.joint_id2name(j) for j in jid], warn=[int(w.number) for w in d.warning])
        env.close()
        print(label, "first past", first, flush=True)
    except Exception as x:
        print(label, "ERROR", type(x).__name__, x, flush=True)
