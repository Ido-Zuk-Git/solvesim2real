"""Numbers and curves of explanation.html, from the logs of the two runs.
Usage: page_data.py AS_IS CORRECTED OUT.json"""
import json
import sys

import numpy as np

OUTLET = np.array([0.00703, 0.0064, 0.0])  # centre of the middle outlet in the strip's frame (cases/plugin/controller.py)
PRONG = 15.2  # mm, length of the prongs: their tips reach the strip's face when the charger is this far above its seat
SEAT = 20.2  # mm, height of the charger's frame above the strip's frame when seated (the same file)


def rot(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


out = {}
for name, d in (("as_is", sys.argv[1]), ("corrected", sys.argv[2])):
    z = dict(np.load(f"{d}/log/state.npz"))
    dt = json.load(open(f"{d}/log/description.json"))["dt"]
    p, n = z["phase"], len(z["phase"])
    t = (np.arange(n) + 1) * dt
    ends = {str(x): int(np.where(p == x)[0][-1]) for x in dict.fromkeys(p.tolist())}
    k = ends["insert"]
    # the hand that inserts: the one whose link6 is nearest the charger
    arm = min(("left", "right"), key=lambda a: np.linalg.norm(z[f"{a}_links"][k, 6, :3] - z["charger"][k, :3]))
    e = {a: z[f"{a}_qtarget"][:, :6] - z[f"{a}_qpos"][:, :6] for a in ("left", "right")}
    off, h, tilt = np.zeros((n, 2)), np.zeros(n), np.zeros(n)
    for i in range(n):
        R = rot(z["socket"][i, 3:7])
        v = R.T @ (z["charger"][i, :3] - z["socket"][i, :3]) - OUTLET
        off[i] = v[:2] * 1e3
        h[i] = v[2] * 1e3 - SEAT
        tilt[i] = np.degrees(np.arccos(min(1.0, abs((R.T @ rot(z["charger"][i, 3:7]))[2, 1]))))
    s = slice(4, n, 5)  # odd entries: the last physics step of each 0.04 s command
    ins = np.where(p == "insert")[0]
    c0 = int(np.where(p == "carry")[0][-1])
    kt = c0 + int(np.where(h[c0:] <= PRONG)[0][0])  # the prong tips reach the height of the strip's face
    out[name] = {
        "success": json.load(open(f"{d}/run.json"))["scene_metrics"]["success"], "arm": arm, "dt": dt,
        "phase_end_s": {a: round(float(t[b]), 3) for a, b in ends.items()},
        "max_error_rad": {a: np.abs(e[a]).max(0).round(4).tolist() for a in e},
        "rms_error_rad": {a: np.sqrt((e[a][: ends["home"]] ** 2).mean(0)).round(4).tolist() for a in e},
        "at_insert_end": {"t": round(float(t[k]), 3), "offset_mm": off[k].round(2).tolist(), "d_mm": round(float(np.hypot(*off[k])), 2), "h_mm": round(float(h[k]), 2),
                          "tilt_deg": round(float(tilt[k]), 2), "error_rad": e[arm][k].round(4).tolist()},
        "at_insert_start": {"t": round(float(t[ins[0]]), 3), "offset_mm": off[ins[0]].round(2).tolist(), "d_mm": round(float(np.hypot(*off[ins[0]])), 2),
                            "h_mm": round(float(h[ins[0]]), 2), "tilt_deg": round(float(tilt[ins[0]]), 2)},
        "at_touch": {"t": round(float(t[kt]), 3), "offset_mm": off[kt].round(2).tolist(), "d_mm": round(float(np.hypot(*off[kt])), 2), "h_mm": round(float(h[kt]), 2),
                     "tilt_deg": round(float(tilt[kt]), 2), "error_rad": e[arm][kt].round(4).tolist()},
        "links_touch": {a: z[f"{a}_links"][kt, :, :3].round(4).tolist() for a in ("left", "right")},
        "charger_touch": z["charger"][kt, :7].round(5).tolist(), "strip_touch": z["socket"][kt, :7].round(5).tolist(),
        "strip_final": z["socket"][-1, :7].round(5).tolist(),
        "final": {"h_mm": round(float(h[-1]), 2), "tilt_deg": round(float(tilt[-1]), 1), "d_mm": round(float(np.hypot(*off[-1])), 2)},
        "links_insert_end": {a: z[f"{a}_links"][k, :, :3].round(4).tolist() for a in ("left", "right")},
        "charger_insert_end": z["charger"][k, :7].round(5).tolist(), "strip_insert_end": z["socket"][k, :7].round(5).tolist(),
        "curve_t": t[s].round(3).tolist(), "curve_h": h[s].round(2).tolist(), "curve_d": np.hypot(off[:, 0], off[:, 1])[s].round(2).tolist(),
        "curve_tilt": tilt[s].round(2).tolist(),
        **{f"curve_q_{a}": z[f"{a}_qpos"][s, :6].round(4).tolist() for a in e}, **{f"curve_target_{a}": z[f"{a}_qtarget"][s, :6].round(4).tolist() for a in e},
    }
json.dump(out, open(sys.argv[3], "w"))
for n, r in out.items():
    print(n, {k: v for k, v in r.items() if not k.startswith(("curve", "links"))})
