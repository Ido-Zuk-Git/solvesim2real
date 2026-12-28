"""page_numbers.py OUT.json LEVER.json COAST.json GEOM.json: every number of the page that is computed from other numbers."""
import json, math, sys
lev, co, ge = (json.load(open(p)) for p in sys.argv[2:5])
a = [v for k, v in lev.items() if k.rstrip("/").endswith("as_is")][0]; rel = co["as_is"]["releases"][-1]; w, J = rel["speed_release"], co["as_is"]["J"]
f = sum(c["force_N"][0] for c in ge["times"]["13.8"]["contacts"]); r = 1.6699 / f   # hand torque at 13.80 s: lever.csv
own = {"0": 4.571e-05, "12": a["own_inertia"], "17": 2.491e-05}                       # seeds 0 and 17: lever.py on their logs
Jr = 0.5 * 0.15 ** 2 / 3; J2 = a["own_inertia"] + 0.0005
o = {"own_inertia": own, "own_inertia_at_steel_density": {k: 7.8 * v for k, v in own.items()}, "heavy_rod_Jr": Jr, "A_over_Jr": 2 / Jr, "F_N": f, "r_m": r,
     "omega0": w, "t_stop_real_upper_s": Jr * w / 0.125, "t_stop_predicted_s": J / .5 * math.log(1 + .5 * w), "t_stop_measured_s": rel["free_time_s"],
     "m_eq_at_r_kg": J / r ** 2, "m_eq_at_tip_kg": J / .0935 ** 2, "disc_0.6m_mass_kg": 4 / .09, "torque_T1_as_is": 1 + .2 + 2 * J * .4, "torque_T1_real": .4 + .02 + 2 * Jr * .4, "J_over_J_corrected": J / J2}
json.dump(o, open(sys.argv[1], "w"), indent=1); print(json.dumps(o, indent=1))
