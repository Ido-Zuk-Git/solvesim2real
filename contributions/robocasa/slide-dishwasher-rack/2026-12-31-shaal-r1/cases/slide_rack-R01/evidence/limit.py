"""limit.py OUT.json LOG [LOG ...]: joint 2, its limit, the torques on it and the rack, from logged runs.

Torques on joint 2 are positive in the sense of q2.  The log keeps the sum of all constraint torques of a joint, so the part of
the joint's stop is recomputed at the logged states (every EVERY steps) with MuJoCo's own forward dynamics.
"""
import json
import sys

import mujoco
import numpy as np
import rlr_log


EVERY = 10


def torques(lg, m, j):
    """Per sampled step: time, stop, contact (and friction), motor, gravity and velocity terms, M qacc, all on joint j (Nm)."""
    d = mujoco.MjData(m)
    dof = m.jnt_dofadr[j]
    rows, worst, law = [], 0.0, {}
    for k in range(0, len(lg.time) - 1, EVERY):
        d.qpos[:], d.qvel[:], d.ctrl[:] = lg.qpos[k], lg.qvel[k], lg.ctrl[k]
        d.qacc_warmstart[:] = lg.qacc[k]
        mujoco.mj_forward(m, d)
        stop = 0.0
        for i in range(d.nefc):
            if d.efc_type[i] == mujoco.mjtConstraint.mjCNSTR_LIMIT_JOINT and d.efc_id[i] == j:
                side = 1.0 if d.qpos[m.jnt_qposadr[j]] < 0 else -1.0  # the lower stop pushes up, the upper one down
                stop += side * d.efc_force[i]
                # at rest MuJoCo's constraint gives force = K I (overshoot) / R (efc_KBIP: K, B, I; efc_R)
                kk, bb, ii = (float(x) for x in np.array(d.efc_KBIP).reshape(-1, 4)[i][:3])
                over = -float(d.efc_pos[i])
                law[f"{lg.time[k]:.2f}"] = dict(
                    overshoot_mrad=1e3 * over,
                    K_per_s2=kk,
                    B_per_s=bb,
                    I=ii,
                    R_per_kgm2=float(d.efc_R[i]),
                    stiffness_Nm_per_mrad=1e-3 * kk * ii / float(d.efc_R[i]),
                    torque_from_law_Nm=kk * ii * over / float(d.efc_R[i]),
                    torque_from_solver_Nm=float(d.efc_force[i]),
                )
        tot = d.qfrc_constraint[dof]
        worst = max(worst, abs(tot - lg.qfrc_constraint[k][dof]))
        ma = d.qfrc_actuator[dof] + d.qfrc_passive[dof] + tot - d.qfrc_bias[dof]
        rows.append([lg.time[k], stop, tot - stop, d.qfrc_actuator[dof], d.qfrc_bias[dof], ma])
    return np.array(rows, float), float(worst), law


def series(path):
    lg = rlr_log.Log(path)
    m = lg.model()
    jid = {m.joint(i).name: i for i in range(m.njnt)}
    j = jid["robot0_joint2"]
    r = next(i for n, i in jid.items() if n.endswith("rack1_joint"))
    dof = m.jnt_dofadr[j]
    tq, worst, law = torques(lg, m, j)
    return dict(
        tq=tq,
        worst=worst,
        law=law,
        t=np.array(lg.time),
        q2=np.array(lg.qpos[:, m.jnt_qposadr[j]]),
        range=[float(x) for x in m.jnt_range[j]],
        motor=np.nan_to_num(np.array(lg.qfrc_actuator[:, dof])),
        rack=np.array(lg.qpos[:, m.jnt_qposadr[r]]),
        rack_range=[float(x) for x in m.jnt_range[r]],
        solref=[float(x) for x in m.jnt_solref[j]],
        solimp=[float(x) for x in m.jnt_solimp[j]],
        arm=np.array(lg.qpos[:, [m.jnt_qposadr[jid[f"robot0_joint{k}"]] for k in range(1, 8)]]),
        arm_range=np.array([m.jnt_range[jid[f"robot0_joint{k}"]] for k in range(1, 8)]),
    )


FER = 1.7628  # rad, the FER's joint 2 limit

if __name__ == "__main__":
    out, fig = {}, {}
    for p in sys.argv[2:]:
        s = series(p)
        t, q, mo, x = s["t"], s["q2"], s["motor"], s["rack"]
        T, st = s["tq"][:, 0], s["tq"][:, 1]
        past = (s["arm"] < s["arm_range"][:, 0]) | (s["arm"] > s["arm_range"][:, 1])
        below = q < -FER
        k = int(np.argmax(below)) if below.any() else None
        lo, hi = s["rack_range"]
        pull = json.load(open(p.rstrip("/") + "/run.json"))["scene_metrics"]["pull"]
        on = np.abs(st) > 1.0
        i = int(np.abs(st).argmax())
        out[p.rstrip("/").split("/")[-1]] = dict(
            joint2_range_rad=s["range"],
            joints_ever_past_their_range=[int(n) + 1 for n in np.nonzero(past.any(0))[0]],
            joint2_min_rad=float(q.min()),
            joint2_min_past_FER_limit_mrad=float((-FER - q.min()) * 1e3),
            t_first_past_FER_limit_s=None if k is None else float(t[k]),
            rack_then_m=None if k is None else float(x[k]),
            rack_start_m=float(x[0]),
            rack_end_m=float(x[-1]),
            rack_travel_m=hi - lo,
            rack_success_line_m=lo + (0.95 if pull else 0.05) * (hi - lo),
            time_past_FER_limit_s=float(below.sum() * (t[1] - t[0])),
            time_with_stop_torque_above_1Nm_s=float(on.sum() * EVERY * (t[1] - t[0])),
            stop_torque_max_Nm=float(st.max()),
            stop_torque_max_at_s=float(T[i]),
            stop_torque_median_while_on_Nm=float(np.median(st[on])) if on.any() else 0.0,
            time_motor_pushes_into_the_stop_s=float((on & (s["tq"][:, 3] < 0)).sum() * EVERY * (t[1] - t[0])),
            torques_Nm_at={
                f"{a:.2f}": dict(zip(["stop", "contact", "motor", "gravity", "inertia"], map(float, s["tq"][int(np.argmin(np.abs(T - a))), 1:])))
                for a in (8.0, 8.5, 9.5, 12.0)
            },
            stop_law_at={a: s["law"][a] for a in ("9.50", "11.00", "12.00", "12.50") if a in s["law"]},
            recomputed_total_differs_from_log_by_at_most_Nm=s["worst"],
            motor_torque_max_Nm=float(np.abs(mo).max()),
            arm_motion_after_crossing_rad=None if k is None else float(np.abs(s["arm"][k:] - s["arm"][k]).max()),
            solref=s["solref"],
            solimp=s["solimp"],
            episode_s=float(t[-1]),
        )
        fig[p.rstrip("/").split("/")[-1]] = dict(
            columns=["t_s", "past_limit_mrad", "stop_Nm", "contact_Nm", "motor_Nm", "gravity_Nm", "rack_m"],
            rows=[
                [round(float(v), 5) for v in (t[c], -1e3 * (q[c] + FER), *s["tq"][c // EVERY][1:5], x[c])]
                for c in range(0, len(t) - 1, 5 * EVERY)
            ],
        )
    json.dump(out, open(sys.argv[1], "w"), indent=1)
    json.dump(fig, open(sys.argv[1].replace(".json", "_curves.json"), "w"))
    print(json.dumps(out, indent=1))
