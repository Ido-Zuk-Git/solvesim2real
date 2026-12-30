"""gate.py RUN...   wider gates: share of control steps on / share of loaded steps (> 5 N gripper and bolt) missed, for tool radius R (mm), open grippers counted or not, hold time H (s)"""
import json, sys, numpy as np
def rot(q, v): u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
RES = {}
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); F = np.abs(Z["nut_contact"][..., 3]); B = np.array([D["bolts_xy_top_m"][k] for k in sorted(D["bolts_xy_top_m"])]); A = ("left", "right"); n = len(F)
    T = np.stack([Z[a + "_link_pose"][:, 6, :3] + rot(Z[a + "_link_pose"][:, 6, 3:], np.array([.145, 0, 0])) for a in A], 1); gt = np.stack([Z[a + "_joint_target"][:, 6] for a in A], 1)
    for R in (35, 50, 65):
        for op in (0, 1):
            for H in (0, .5, 1.):
                S = np.zeros(n, bool); miss = tot = 0
                for k in range(3):
                    p = Z[f"nut{k}_pose"][:, :3]; l = (F[:, k, 1] > 5) & (F[:, k, 2:6].sum(1) > 5); near = np.linalg.norm(T - p[:, None], axis=2) < R / 1e3
                    if not op: near &= gt < .95 * .044
                    ov = (np.hypot(p[:, None, 0] - B[:, 0], p[:, None, 1] - B[:, 1]).min(1) < .025) & (p[:, 2] - .0086 < B[0, 2] + .006); c = (near.any(1) & ov)[::10]; h = int(H / .04); c = np.convolve(c, np.ones(h + 1))[:len(c)] > 0; on = np.repeat(c, 10)[:n]; S |= on; miss += (l & ~on).sum(); tot += l.sum()
                RES.setdefault((R, op, H), []).append((S.mean(), miss / max(1, tot)))
for k, v in RES.items(): print("R%d open%d hold%.1f" % k, " ".join("%.2f/%.3f" % x for x in v), " mean %.2f/%.3f" % tuple(np.mean(v, 0)))
