"""How far joint 2 stays behind the motions recorded on the benchmark's real X5 arms (and in its simulated demonstrations),
with ARX's gains and with the shipped ones: one-joint calculation (inertia, spring, damper). Each command is a straight ramp of the target from the
last command to the new one, as ARX's controller does (the scene itself ramps from the measured angle), without and with the ramp's slope sent as target speed.
It is a calculation, not a measurement: the recordings do not contain the real arm's own lag.
Usage: recorded_motions.py JOINTS.npz JOINT_RESPONSE.txt OUT.txt"""
import json
import re
import sys

import numpy as np

z = np.load(sys.argv[1])
I = json.loads(re.search(r"joints 1-6: (\[.*?\])", open(sys.argv[2]).read()).group(1))[1]
GAINS = {"as shipped (4400, 40)": (4400.0, 40.0), "ARX library (150, 1)": (150.0, 1.0)}
out = [f"joint 2, inertia {I} kg m2; |goal - angle| at the end of each command (rad): median, 95th percentile, largest"]
for n in sorted({k.split("|")[0] for k in z.files}):
    hz = float(z[f"{n}|hz"])
    for a in ("left", "right"):
        tgt = z[f"{n}|{a}|action"][:, 1].astype(float)
        if np.ptp(tgt) < 0.05:
            continue
        m = int(round(1 / hz / 1e-4))
        for g, (kp, kd) in GAINS.items():
            for speed in (0, 1):
                q, v, last, e = tgt[0], 0.0, tgt[0], []
                for x in tgt:
                    slope = (x - last) * hz
                    for i in range(m):
                        v += 1e-4 * (kp * (last + (i + 1) / m * (x - last) - q) + kd * (speed * slope - v)) / I
                        q += 1e-4 * v
                    last = x
                    e.append(abs(x - q))
                out.append(f"{n:22s} {a:5s} {hz:g} Hz  {g:22s} {'with' if speed else 'no  '} target speed  {np.median(e):.4f} {np.percentile(e, 95):.4f} {max(e):.4f}")
open(sys.argv[3], "w").write("\n".join(out) + "\n")
print("\n".join(out))
