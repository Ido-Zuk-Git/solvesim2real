"""demos.py DEMOS.npz --out FILE.json : largest gap between the two fingers' openings in each of LIBERO's 50 published demonstrations (after step 10)."""
import argparse, json
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("--out", required=True); a = ap.parse_args()
z = np.load(a.npz, allow_pickle=True); ks = [k for k in z.files if k.endswith("gripper_states")]
g = [np.abs(np.abs(z[k][10:, 0]) - np.abs(z[k][10:, 1])).max() * 1e3 for k in ks]
r = {"demos": len(g), "min_med_max_mm": [round(float(f(g)), 1) for f in (np.min, np.median, np.max)], "above_10mm": int(np.sum(np.array(g) > 10))}
json.dump(r, open(a.out, "w")); print(r)
