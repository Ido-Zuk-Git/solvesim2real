"""real_stops.py JOINTS.npz OUT.txt: how much do the recorded arms still swing after a joint stops?  For every stop of joint 2
or 3 (the commanded or measured speed falls from above 0.5 rad/s to rest within 0.3 s), the swing that is left in the following
0.6 s: half the peak-to-peak angle after a straight line is taken out.  Real and simulated recordings, joints from demo_joints.npz."""
import sys

import numpy as np

z = np.load(sys.argv[1])
out = []
for n in sorted({k.split("|")[0] for k in z.files}):
    hz = float(z[f"{n}|hz"])
    w, r = int(0.6 * hz), int(0.3 * hz)
    for j in (1, 2):
        left = []
        for a in ("left", "right"):
            q = z[f"{n}|{a}|state"][:, j].astype(float)
            v = np.gradient(q) * hz
            i = 1
            while i < len(q) - w - r:
                if abs(v[i]) > 0.5 and abs(q[i + r + w - 1] - q[i + r]) < 0.01 and np.abs(np.convolve(v[i + r : i + r + w], np.ones(5) / 5, "valid")).max() < 0.1:
                    s = q[i + r : i + r + w]
                    t = np.arange(w)
                    s = s - np.polyval(np.polyfit(t, s, 1), t)
                    left.append(np.ptp(s) / 2)
                    i += r + w
                else:
                    i += 1
        s = f"median {np.median(left):.4f} largest {np.max(left):.4f} rad" if left else "no stop found"
        out.append(f"{n:20s} joint {j + 1}: {len(left):2d} stops, swing left: {s}")
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("\n".join(out))
