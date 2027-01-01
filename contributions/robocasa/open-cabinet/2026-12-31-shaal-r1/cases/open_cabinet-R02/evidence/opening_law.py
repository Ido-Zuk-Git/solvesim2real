"""The opening at which two fingers stop on a round bar, from geometry alone, against the gripper-alone test.
usage: opening_law.py OUT.json HAND_ALONE.json
round bar: w(u) = 2 max over |c| <= r of [ sqrt(r^2 - c^2) - s(L - u + c) ], not below 0;
rectangular bar: w(u) = 2 (a - smallest s over the bar's depth); s(z): the finger's inner surface (mm)"""
import json
import sys
from pathlib import Path

import numpy as np

L = 53.9


def s_sim(z):  # the wedge, and the pad that stands 0.5 mm proud of it from 33 to 49 mm
    z = np.asarray(z, float)
    s = np.interp(z, [0.1, 42.0, 53.9], [2.56, -0.1, -0.1])
    s = np.where((z >= 33) & (z <= 49), -0.5, s)
    return np.where((z < 0) | (z > L), 99.0, s)


def s_real(z):  # foot, root, oblique part, fingertip (the grooves, which a bar along them enters, are left out)
    z = np.asarray(z, float)
    s = np.where(z < 4, 2.5, np.where(z < 18, 11.5, np.where(z < 36, 17.4 + (z - 18) * (8.0 - 17.4) / 18, 0.0)))
    return np.where((z < 0) | (z > L + 0.1), 99.0, s)


def opening(s, r, u):
    """r: radius of a round bar, or (half width a, half depth b) of a rectangular one"""
    if isinstance(r, tuple):
        c = np.linspace(-r[1], r[1], 4001)
        g = r[0] - s(L - u + c)
    else:
        c = np.linspace(-r, r, 4001)
        g = np.sqrt(np.maximum(r * r - c * c, 0)) - s(L - u + c)
    k = int(np.argmax(g))
    return max(0.0, 2 * float(g[k])), float(c[k])


if __name__ == "__main__":
    test = json.loads(Path(sys.argv[2]).read_text())
    res = {}
    for name, s in (("as_is", s_sim), ("corrected", s_real)):
        res[name] = {}
        for key, r in (("5.9", 5.9), ("12.4", 12.4), ("11.7x7.7", (11.7, 7.7))):
            row = {}
            for u in np.arange(4, 40, 1.0):
                w, c = opening(s, r, u)
                t = test[name]["bar"][key].get("%g" % u)
                row["%g" % u] = dict(law_mm=round(w, 2), contact_c_mm=round(c, 2), test_mm=t and t["opening_mm"])
            res[name][key] = row
            e = [abs(v["law_mm"] - v["test_mm"]) for v in row.values() if v["test_mm"] is not None]
            print(name, "r", r, "law against test: largest difference %.2f mm, median %.2f" % (max(e), float(np.median(e))), {k: (v["law_mm"], v["test_mm"]) for k, v in row.items() if v["test_mm"] is not None and int(k) % 4 == 2})
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
