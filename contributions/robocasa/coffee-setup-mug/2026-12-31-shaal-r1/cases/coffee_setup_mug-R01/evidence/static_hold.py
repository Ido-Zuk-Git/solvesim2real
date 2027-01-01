"""static_hold.py RUN_DIR OUT.json [T_LOG]: no controller. Restore the logged as-is state at log time T_LOG (mug held in the air),
hold every joint except the two fingers and the mug fixed, and simulate 1 s with another mug mass and another finger force.
Prints how far the mug turns in the hand. The finger force: 'as is' = the model's own actuators; 'N newton' = constant force."""
import copy, json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log

L = rlr_log.Log(sys.argv[1]); t = float(sys.argv[3]) if len(sys.argv) > 3 else 8.5
i = int(np.searchsorted(L.time, t)); rows = []
def rot(d, b): return d.xmat[b].reshape(3, 3).copy()
for grip in ("as is", 30, 70):
    for mass in (None, 0.05, 0.10, 0.15, 0.20, 0.25, 0.327, 0.357):
        m = copy.deepcopy(L.model()); d = mujoco.MjData(m)
        b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); h = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "gripper0_right_right_gripper")
        if mass is not None:
            k = mass / m.body_mass[b]; m.body_mass[b] *= k; m.body_inertia[b] *= k; mujoco.mj_setConst(m, d)
        d.qpos[:] = L.qpos[i]; d.qvel[:] = 0; d.ctrl[:] = L.ctrl[i]
        act = [a for a in range(m.nu) if "finger_joint" in (m.actuator(a).name or "")]; assert len(act) == 2
        fj = [m.actuator_trnid[a, 0] for a in act]
        mj = [j for j in range(m.njnt) if m.jnt_bodyid[j] == b][0]
        free_q = [m.jnt_qposadr[j] for j in fj] + list(range(m.jnt_qposadr[mj], m.jnt_qposadr[mj] + 7))
        free_v = [m.jnt_dofadr[j] for j in fj] + list(range(m.jnt_dofadr[mj], m.jnt_dofadr[mj] + 6))
        fq = np.setdiff1d(np.arange(m.nq), free_q); fv = np.setdiff1d(np.arange(m.nv), free_v); q0 = d.qpos[fq].copy()
        if grip != "as is":
            for a, j in zip(act, fj):  # constant closing force, as a force-controlled hand holds it
                s = -1.0 if m.jnt_range[j, 1] > 0.01 else 1.0
                m.actuator_gainprm[a, 0] = 0; m.actuator_biasprm[a, :3] = [s * grip, 0, 0]; m.actuator_forcerange[a] = [-grip, grip]
        mujoco.mj_forward(m, d); R0 = rot(d, h).T @ rot(d, b); z0 = d.xpos[b, 2]
        for _ in range(500):
            mujoco.mj_step(m, d); d.qpos[fq] = q0; d.qvel[fv] = 0
        mujoco.mj_forward(m, d)
        turn = float(np.degrees(np.arccos(np.clip((np.trace(R0.T @ rot(d, h).T @ rot(d, b)) - 1) / 2, -1, 1))))
        rows.append(dict(grip=grip, mug_mass_kg=round(float(m.body_mass[b]), 4), turn_deg_after_1s=round(turn, 1), drop_mm=round(float(z0 - d.xpos[b, 2]) * 1e3, 1)))
        print(rows[-1], flush=True)
json.dump(dict(run=sys.argv[1], log_time_s=t, rows=rows), open(sys.argv[2], "w"), indent=1)
