"""Joint-5 torque statistics of the scene, per seed, for one version (an export of $RUN's run.json).
Usage: PYTHONPATH=<export>:cases/nut_assembly $PY j5_stats.py OUT.json SEED [SEED ...]
Per seed: peak |tau_5| (actuator_force of torq_j5, N m), also after t = 0.5 s, physics steps and time with |tau_5| > 12 N m,
peak |armature_5 * qacc_5| (N m), peak |qacc_5| (rad/s^2), success. Physics step 2 ms."""
import json, sys
import numpy as np
import run as R

out_path, seeds = sys.argv[1], [int(s) for s in sys.argv[2:]]
res = {}
for s in seeds:
    rec = {"tau": [], "qacc": []}
    arm = {}

    def on_step(env, k, phase):
        m, d = env.sim.model._model, env.sim.data._data
        if not arm:
            j = m.joint("robot0_joint5")
            arm["dof"] = int(j.dofadr[0]); arm["a"] = float(m.dof_armature[arm["dof"]])
            arm["act"] = m.actuator("robot0_torq_j5").id
            arm["range"] = m.actuator_ctrlrange[arm["act"]].tolist()
        if k > 0:
            rec["tau"].append(float(d.actuator_force[arm["act"]])); rec["qacc"].append(float(d.qacc[arm["dof"]]))

    out = R.run_episode(s, on_step=on_step)
    tau, qacc = np.array(rec["tau"]), np.array(rec["qacc"])
    over = np.abs(tau) > 12.0
    res[s] = {"peak_abs_tau5_Nm": float(np.abs(tau).max()), "t_peak_s": float((np.abs(tau).argmax() + 1) * 0.002),
              "steps_over_12": int(over.sum()), "peak_abs_tau5_after_0p5s_Nm": float(np.abs(tau[250:]).max()), "time_over_12_after_0p5s_s": float(over[250:].sum() * 0.002), "time_over_12_s": float(over.sum() * 0.002),
              "steps_at_limit": int((np.abs(tau) >= abs(arm["range"][1]) - 1e-9).sum()),
              "peak_abs_armature_term_Nm": float(np.abs(arm["a"] * qacc).max()), "peak_abs_qacc5": float(np.abs(qacc).max()),
              "armature5": arm["a"], "ctrlrange5": arm["range"], "success": out["success"], "nuts_on_pegs": out["nuts_on_pegs"]}
    print(s, res[s], flush=True)
json.dump(res, open(out_path, "w"), indent=1)
