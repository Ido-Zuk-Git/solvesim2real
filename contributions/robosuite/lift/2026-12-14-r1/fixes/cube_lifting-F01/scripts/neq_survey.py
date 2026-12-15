"""Equality constraints in the compiled models of environments, robots and grippers (which bodies/joints/tendons).
usage: neq_survey.py --out X.json"""
import argparse, json, mujoco, numpy as np
p = argparse.ArgumentParser(); p.add_argument("--out", required=True); a = p.parse_args()
import robosuite as suite
from robosuite.models.grippers import GRIPPER_MAPPING
cfgs = [("Lift", "Panda", g) for g in GRIPPER_MAPPING if g not in (None, "WipingGripper")]
cfgs += [("Lift", r, "default") for r in ["Sawyer", "Jaco", "Kinova3", "IIWA", "UR5e"]]
cfgs += [(e, "Panda", "default") for e in ["Stack", "NutAssembly", "PickPlace", "Door", "Wipe", "ToolHang"]]
cfgs += [(e, "Panda,Panda", "default") for e in ["TwoArmLift", "TwoArmPegInHole", "TwoArmHandover", "TwoArmTransport"]]
cfgs += [("TwoArmLift", "Baxter", "default")]
out = []
for env_name, robots, g in cfgs:
    kw = dict(robots=robots.split(",") if "," in robots else robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
    if g != "default": kw["gripper_types"] = g
    try:
        env = suite.make(env_name, **kw); env.reset(); m = env.sim.model._model
        eqs = []
        for i in range(m.neq):
            t = mujoco.mjtEq(m.eq_type[i]).name
            o1, o2 = m.eq_obj1id[i], m.eq_obj2id[i]
            objt = {"mjEQ_JOINT": mujoco.mjtObj.mjOBJ_JOINT, "mjEQ_TENDON": mujoco.mjtObj.mjOBJ_TENDON}.get(t, mujoco.mjtObj.mjOBJ_BODY)
            eqs.append(f"{t}:{mujoco.mj_id2name(m, objt, o1)}/{mujoco.mj_id2name(m, objt, o2) if o2 >= 0 else '-'}")
        nfl = int(np.sum(m.dof_frictionloss > 0)); ntfl = int(np.sum(m.tendon_frictionloss > 0)) if m.ntendon else 0
        out.append(dict(env=env_name, robots=robots, gripper=g, neq=int(m.neq), eq=eqs, dof_frictionloss=nfl, tendon_frictionloss=ntfl))
        env.close()
    except Exception as e:
        out.append(dict(env=env_name, robots=robots, gripper=g, error=repr(e)[:200]))
    print(json.dumps(out[-1]))
json.dump(out, open(a.out, "w"), indent=1)
