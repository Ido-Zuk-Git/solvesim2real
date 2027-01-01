"""frozen_arm.py RUN_DIR OUT.json T_LOG: the grasp without the robot's controller.
Restore the logged state of the corrected run at log time T_LOG (mug held level in the air), hold every joint except the two fingers
and the mug fixed, and simulate 1 s with another squeeze: "as is" = the simulator's own motor law (spring 1000 N/m, at most 20 N),
or a constant force per finger; for two friction coefficients of pad on mug (the simulator's 2.0, and 1.0), and for
the mug at the 0.259 kg that its visible walls have in ceramic (case R01, mug_7) instead of the 0.353 kg of this version.
Prints the turn of the mug in the hand and its drop."""
import copy, json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log

L = rlr_log.Log(sys.argv[1]); t = float(sys.argv[3]); i = int(np.searchsorted(L.time, t)); M = L.model(); rows = []
B = mujoco.mj_name2id(M, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); H = mujoco.mj_name2id(M, mujoco.mjtObj.mjOBJ_BODY, "gripper0_right_right_gripper")
pads = [g for g in range(M.ngeom) if "pad_collision" in (M.geom(g).name or "")]; mug = [g for g in range(M.ngeom) if M.geom_bodyid[g] == B]
act = [a for a in range(M.nu) if "finger_joint" in M.actuator(a).name]; fj = [int(M.actuator_trnid[a, 0]) for a in act]
mj = [j for j in range(M.njnt) if M.jnt_bodyid[j] == B][0]
free_q = [M.jnt_qposadr[j] for j in fj] + list(range(M.jnt_qposadr[mj], M.jnt_qposadr[mj] + 7))
free_v = [M.jnt_dofadr[j] for j in fj] + list(range(M.jnt_dofadr[mj], M.jnt_dofadr[mj] + 6))
fq, fv = np.setdiff1d(np.arange(M.nq), free_q), np.setdiff1d(np.arange(M.nv), free_v)
rel = lambda d: d.xmat[H].reshape(3, 3).T @ d.xmat[B].reshape(3, 3)
for mu, mass in ((2.0, None), (1.0, None), (2.0, 0.259)):
    for grip in ("as is", 5, 10, 15, 20, 30, 50, 70) if mass is None else ("as is", 15, 30):
        m = copy.deepcopy(M); d = mujoco.MjData(m); m.geom_friction[pads, 0] = mu; m.geom_friction[mug, 0] = np.minimum(m.geom_friction[mug, 0], mu)
        if mass: f = mass / m.body_mass[B]; m.body_mass[B] *= f; m.body_inertia[B] *= f; mujoco.mj_setConst(m, d)
        d.qpos[:] = L.qpos[i]; d.ctrl[:] = L.ctrl[i]; q0 = d.qpos[fq].copy()
        if grip == "as is":
            for a in act: m.actuator_gainprm[a, 0] = 1000; m.actuator_biasprm[a, 1] = -1000; m.actuator_forcerange[a] = [-20, 20]
        else:
            for a, j in zip(act, fj):  # a constant closing force, as a force-controlled hand holds it
                s = -1.0 if m.jnt_range[j, 1] > 0.01 else 1.0
                m.actuator_gainprm[a, 0] = 0; m.actuator_biasprm[a, :3] = [s * grip, 0, 0]; m.actuator_forcerange[a] = [-grip, grip]
        mujoco.mj_forward(m, d); R0 = rel(d).copy(); z0 = float(d.xpos[B, 2])
        for _ in range(500):
            mujoco.mj_step(m, d); d.qpos[fq] = q0; d.qvel[fv] = 0
        mujoco.mj_forward(m, d)
        rows.append(dict(mu=mu, mug_mass_kg=round(float(m.body_mass[B]), 4), force_per_finger_N=grip, turn_deg_after_1s=round(float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ rel(d)) - 1) / 2, -1, 1)))), 1),
                         drop_mm=round((z0 - float(d.xpos[B, 2])) * 1e3, 1)))
        print(rows[-1], flush=True)
json.dump(dict(log_time_s=t, mug_mass_kg=round(float(M.body_mass[B]), 4), rows=rows), open(sys.argv[2], "w"), indent=1)
