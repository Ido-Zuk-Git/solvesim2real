"""side.py RUN_DIR ... --out F.json : energy, solver and warnings of logged scene runs, and the force of the finger link"""
import argparse, json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); a = ap.parse_args(); res = {}
for d in a.runs:
    L = rlr_log.Log(d); g = lambda k: np.asarray(getattr(L, k)); ph = g("phase") > 0; ph[-1] = False
    q = g("qpos")[:, 7:9]; v = g("qvel")[:, 7:9]; it = g("solver_niter")
    it = it if it.ndim == 1 else it.max(1)
    res[d] = {"steps": int(ph.sum()), "warnings_total": int(np.abs(g("warning_count")[-1]).sum()), "kinetic_J_max": round(float(g("kinetic_energy")[ph].max()), 4),
              "kinetic_J_median": round(float(np.median(g("kinetic_energy")[ph])), 5), "solver_iterations_median_p99_max": [float(np.median(it[ph])), float(np.percentile(it[ph], 99)), int(it[ph].max())],
              "constraint_rows_median": float(np.median(g("nefc")[ph])), "finger_speed_max_mm_s": round(float(np.abs(v[ph]).max() * 1e3), 1), "gap_mm_max": round(float(np.abs(q[ph].sum(1)).max() * 1e3), 3),
              "finger_motor_N_max": round(float(np.abs(g("actuator_force")[ph][:, 7:9]).max()), 2)}
json.dump(res, open(a.out, "w"), indent=1); [print(k, v) for k, v in res.items()]
