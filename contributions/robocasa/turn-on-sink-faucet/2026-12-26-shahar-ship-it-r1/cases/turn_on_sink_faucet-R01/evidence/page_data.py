"""page_data.py OUT.json LEVER.csv: the curves and the instant drawn on the page (seed 12; rows of lever.py, every 0.02 s)."""
import csv, json, sys
d = {}
for r in csv.DictReader(open(sys.argv[2])):
    d.setdefault(r["run"], []).append([float(r[k]) for k in ("t_s", "angle_rad", "speed_rad_s", "temp_rad", "hand_torque_Nm", "friction_torque_Nm", "damping_torque_Nm", "inertial_torque_Nm", "normal_force_N")])
o = {k: [x for x in v if 11.9 <= x[0] <= 15.7] for k, v in d.items() if k in ("as_is", "corrected")}
json.dump(o, open(sys.argv[1], "w")); print({k: len(v) for k, v in o.items()})
