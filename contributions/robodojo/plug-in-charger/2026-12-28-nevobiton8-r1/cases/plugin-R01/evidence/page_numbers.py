"""The numbers put into the equations of explanation.html: joint 2 of the inserting arm, seed 2.
Usage: page_numbers.py PAGE_DATA.json JOINT_RESPONSE.txt OUT.json"""
import json
import re
import sys

import numpy as np

r = json.load(open(sys.argv[1]))["corrected"]
I = json.loads(re.search(r"joints 1-6: (\[.*?\])", open(sys.argv[2]).read()).group(1))[1]
kp, kd, kps, kds = 150.0, 1.0, 4400.0, 40.0
x = np.array(r[f"curve_target_{r['arm']}"])[::2, 1]  # one target per 0.04 s command
v = np.diff(x) / 0.04
a = np.diff(v) / 0.04
k = int(r["phase_end_s"]["insert"] / 0.04)
v, a = float(np.abs(v[:k]).max()), float(np.abs(a[:k]).max())
out = {"I2": I, "T_arx": 2 * I / kd, "T_shipped": 2 * I / kds, "zeta_arx": kd / 2 / (kp * I) ** 0.5, "zeta_shipped": kds / 2 / (kps * I) ** 0.5,
       "vmax_target_joint2": v, "lag_arx": kd * v / kp, "lag_shipped": kds * v / kps, "amax_target_joint2": a, "acc_lag_arx": I * a / kp, "acc_lag_shipped": I * a / kps}
json.dump(out, open(sys.argv[3], "w"), indent=1)
print(out)
