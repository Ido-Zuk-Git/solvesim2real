"""press2.py z|norm URDF RUN...   gate 'the drives pull the tool point towards the bolt by more than X mm' (Jacobian x joint error, z part): share on with hold / steps with > 20 N push missed (without the steps' first 40 ms) / loaded slips"""
import json, sys, numpy as np, xml.etree.ElementTree as ET
def rot(q, v): u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
AX = {}
for j in ET.parse(sys.argv[2]).getroot().iter("joint"):
    if j.find("axis") is not None: AX[j.get("name")] = np.array(list(map(float, j.find("axis").get("xyz").split())))
MODE = sys.argv.pop(1); R = {}; Q = {"push": [], "other": []}
for d in sys.argv[2:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); C = Z["nut_contact"]; B = np.array([D["bolts_xy_top_m"][k] for k in sorted(D["bolts_xy_top_m"])]); n = len(C); X = np.full(n, -1.); G = np.zeros(n, bool); PU = np.zeros(n, bool)
    for ai, a in enumerate(("left", "right")):
        L = Z[a + "_link_pose"]; T = L[:, 6, :3] + rot(L[:, 6, 3:], np.array([.145, 0, 0])); er = Z[a + "_joint_target"][:, :6] - Z[a + "_joint_pos"][:, :6]; cl = Z[a + "_joint_target"][:, 6] < .0418
        Jz = np.stack([np.cross(rot(L[:, i, 3:], AX[f"joint{i}"][None]), T - L[:, i, :3])[:, 2] for i in range(1, 7)], 1)
        dq = np.diff(Z[a + "_joint_pos"][:, :6], axis=0); chk = np.corrcoef((Jz[:-1] * dq).sum(1), np.diff(T[:, 2]))[0, 1]
        J3 = np.stack([np.cross(rot(L[:, i, 3:], AX[f"joint{i}"][None]), T - L[:, i, :3]) for i in range(1, 7)], 1)
        s = 1e3 * np.linalg.norm((J3 * er[:, :, None]).sum(1), axis=1) if MODE == "norm" else -1e3 * (Jz * er).sum(1)
        for k in range(3):
            p = Z[f"nut{k}_pose"][:, :3]; g = (np.linalg.norm(T - p, axis=1) < .05) & (np.hypot(p[:, None, 0] - B[:, 0], p[:, None, 1] - B[:, 1]).min(1) < .025) & (p[:, 2] - .0086 < B[0, 2] + .006); f = -C[:, k, 2 + 2 * ai:4 + 2 * ai, 2].sum(1) > 20
            X = np.where(g, np.maximum(X, s), X); G |= g; PU |= f; Q["push"].append(s[g & f]); Q["other"].append(s[g & ~f])
    for x in (.5, 1, 2, 3, 5):
        for H in (0, 4, 8): c = (X > x)[::10]; h = np.repeat(np.convolve(c, np.ones(H + 1))[:len(c)] > 0, 10)[:n]; R.setdefault((x, H), []).append((h.mean(), (PU & ~h).sum() / max(1, PU.sum())))
    print(d.split("/")[-1], f"check J: corr {chk:.3f}; gate {G.mean():.2f}, pushed {PU.mean():.3f}")
for k, v in Q.items(): print(k, "mm towards the bolt q1/10/50/90/99", np.quantile(np.concatenate(v), [.01, .1, .5, .9, .99]).round(2))
for k, v in R.items(): print("X %.1f mm hold %d" % k, " ".join("%.2f/%.2f" % y for y in v))
