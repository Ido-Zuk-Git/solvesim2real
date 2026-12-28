"""one_finger.py OUT.json: in every recorded human demonstration of the benchmark (102), while the drawer is pulled (3-31 cm open): how far apart the two
fingers are, how fast the drawer moves, and what the simulated drawer resists (its damping, 10 N s/m, times that speed)."""
import json, sys, numpy as np
from pathlib import Path
out = {}
for p in sorted(Path("cases/open_drawer/inputs").glob("demo_*.npz")):
    k = int(p.stem[5:]); z = np.load(p); names = list(map(str, z["joint"])); ad = z["qpos_adr"]
    st = np.load(f"assets/demos/lerobot/extras/episode_{k:06d}/states.npz")["states"]; Q = st[:, 1:1 + int(ad[-1])]; t = st[:, 0]
    ix = lambda s: ad[[i for i, m in enumerate(names) if m.endswith(s)][0]]
    o = -Q[:, ix(json.loads(str(z["meta"]))["fixture_refs"]["drawer"] + "_slidejoint")]; mv = (o > .03) & (o < .31)
    a, b = Q[mv, ix("finger_joint1")], -Q[mv, ix("finger_joint2")]
    sp = float(np.median(np.abs(np.gradient(o, t))[mv]))
    out[k] = dict(nearer_mm=round(float(np.median(np.minimum(a, b))) * 1e3, 2), farther_mm=round(float(np.median(np.maximum(a, b))) * 1e3, 2), speed_m_s=round(sp, 3), resistance_N=round(10 * sp, 2))
one = [k for k, r in out.items() if r["nearer_mm"] < 1 and r["farther_mm"] > 15]
sp = [r["speed_m_s"] for r in out.values()]
s = dict(demonstrations=len(out), one_finger=len(one), median_speed=float(np.median(sp)), p10_speed=float(np.percentile(sp, 10)), p90_speed=float(np.percentile(sp, 90)))
s["median_resistance_N"] = 10 * s["median_speed"]
json.dump(dict(summary=s, one_finger=one, demos=out), open(sys.argv[1], "w"), indent=1); print(s)
