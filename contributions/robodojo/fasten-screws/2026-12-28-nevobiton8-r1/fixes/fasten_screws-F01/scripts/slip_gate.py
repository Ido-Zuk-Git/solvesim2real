"""slip_gate.py URDF RUN:NUT:TIME...   around a slip, every 40 ms: descent beyond turning, tilt, height, finger force, down push, tool distance and pull (mm) of the nearer arm"""
import json, sys, numpy as np, xml.etree.ElementTree as ET
def rot(q, v): u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
AX = {j.get("name"): np.array(list(map(float, j.find("axis").get("xyz").split()))) for j in ET.parse(sys.argv[1]).getroot().iter("joint") if j.find("axis") is not None}
for a in sys.argv[2:]:
    d, i, T0 = a.split(":"); D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; P = Z[f"nut{i}_pose"]; q = P[:, 3:]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); z = 8.6 - 1000 * (P[:, 2] - b[2]); e = z + np.degrees(np.unwrap(2 * np.arctan2(q[:, 2], q[:, 3]))) / 120; F = Z["nut_contact"][:, int(i)]
    ez = rot(q, np.array([[0, 0, 1.]])); tilt = np.degrees(np.arccos(np.clip(np.abs(ez[:, 2]), 0, 1))); out = []
    for arm in ("left", "right"):
        L = Z[arm + "_link_pose"]; T = L[:, 6, :3] + rot(L[:, 6, 3:], np.array([.145, 0, 0])); er = Z[arm + "_joint_target"][:, :6] - Z[arm + "_joint_pos"][:, :6]
        J = np.stack([np.cross(rot(L[:, k, 3:], AX[f"joint{k}"][None]), T - L[:, k, :3]) for k in range(1, 7)], 1); out.append((1e3 * np.linalg.norm(T - P[:, :3], axis=1), 1e3 * (J * er[:, :, None]).sum(1), Z[arm + "_joint_target"][:, 6]))
    print(a, "\n    t   slip  tilt depth  finger  down | arm dist  pull xyz  grip target")
    for k in range(np.searchsorted(t, float(T0) - .5), min(len(t), np.searchsorted(t, float(T0) + .4)), 10):
        m = int(out[1][0][k] < out[0][0][k]); g, u, c = out[m]; print("%6.2f %5.1f %5.1f %5.1f %7.0f %5.0f | %s %4.0f  %5.1f %5.1f %5.1f  %.4f" % (t[k], e[k], tilt[k], z[k], F[k, 2:6, 3].sum(), -F[k, 2:6, 2].sum(), "LR"[m], g[k], *u[k], c[k]))
