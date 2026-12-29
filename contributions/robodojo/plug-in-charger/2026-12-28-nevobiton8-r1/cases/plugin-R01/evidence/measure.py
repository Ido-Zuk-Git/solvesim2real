"""Tracking error of the arms and what it does to the charger, from the logs of two runs.
Usage: measure.py AS_IS CORRECTED OUT.json"""
import json
import sys

import numpy as np


def load(d):
    z = dict(np.load(f"{d}/log/state.npz"))
    z["dt"] = json.load(open(f"{d}/log/description.json"))["dt"]
    return z


def one(d):
    z = load(d)
    p, r = z["phase"], {"run": d, "success": json.load(open(f"{d}/run.json"))["scene_metrics"]["success"]}
    order = [str(x) for i, x in enumerate(p) if i == 0 or p[i - 1] != x]
    for a in ("left", "right"):
        e = z[f"{a}_qtarget"][:, :6] - z[f"{a}_qpos"][:, :6]
        r[f"{a}_max_error_rad"] = np.abs(e).max(0).round(4).tolist()
        r[f"{a}_max_speed_rad_s"] = np.abs(z[f"{a}_qvel"][:, :6]).max(0).round(2).tolist()
    r["phases"] = {}
    for ph in order:
        i = np.where(p == ph)[0]
        k = i[-1]
        q = z["charger"][k]
        s = z["socket"][k]
        w, x, y, zz = q[3:7]
        up = np.array([2 * (x * y - w * zz), w * w - x * x + y * y - zz * zz, 2 * (y * zz + w * x)])  # charger's y axis
        r["phases"][ph] = {
            "t0": round(float(i[0] * z["dt"]), 3), "t1": round(float((k + 1) * z["dt"]), 3),
            "charger_minus_strip_mm": ((q[:3] - s[:3]) * 1e3).round(2).tolist(),
            "charger_axis_from_vertical_deg": round(float(np.degrees(np.arccos(min(1, abs(up[2]))))), 2),
            "end_error_rad": {a: (z[f"{a}_qtarget"][k, :6] - z[f"{a}_qpos"][k, :6]).round(4).tolist() for a in ("left", "right")},
            "max_error_rad": {a: float(np.abs(z[f"{a}_qtarget"][i, :6] - z[f"{a}_qpos"][i, :6]).max().round(4)) for a in ("left", "right")},
        }
    return r


out = {"as_is": one(sys.argv[1]), "corrected": one(sys.argv[2])}
json.dump(out, open(sys.argv[3], "w"), indent=1)
for n, r in out.items():
    print(n, "success", r["success"])
    for a in ("left", "right"):
        print("  ", a, "max |error|", r[f"{a}_max_error_rad"], "max speed", r[f"{a}_max_speed_rad_s"])
    for ph, v in r["phases"].items():
        print(f"   {ph:10s} {v['t0']:.2f}-{v['t1']:.2f} charger-strip {v['charger_minus_strip_mm']} tilt {v['charger_axis_from_vertical_deg']} max err {v['max_error_rad']}")
