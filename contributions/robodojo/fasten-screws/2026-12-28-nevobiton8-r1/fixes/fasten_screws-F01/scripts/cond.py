"""cond.py RUN...   candidate conditions for more iterations: share of steps on / share of loaded steps missed (loaded: > 5 N of gripper and of bolt on the same nut)"""
import json, sys, numpy as np
def rot(q, v): u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); F = np.abs(Z["nut_contact"][..., 3]); B = np.array([D["bolts_xy_top_m"][k] for k in sorted(D["bolts_xy_top_m"])]); A = ("left", "right")
    T = np.stack([Z[a + "_link_pose"][:, 6, :3] + rot(Z[a + "_link_pose"][:, 6, 3:], np.array([.14, 0, 0])) for a in A], 1); g = np.stack([Z[a + "_joint_pos"][:, 6] for a in A], 1); gt = np.stack([Z[a + "_joint_target"][:, 6] for a in A], 1); e = np.stack([np.abs(Z[a + "_joint_pos"][:, :6] - Z[a + "_joint_target"][:, :6]).max(1) for a in A], 1); op = g.max()
    ld = np.zeros(len(g), bool); C = {}
    dg = lambda x: x[np.arange(0, len(x)) // 10 * 10]        # conditions are read once per control step
    for k in range(3):
        p = Z[f"nut{k}_pose"][:, :3]; l = (F[:, k, 1] > 5) & (F[:, k, 2:6].sum(1) > 5); dist = np.linalg.norm(T - p[:, None], axis=2)
        ov = (np.hypot(p[:, None, 0] - B[:, 0], p[:, None, 1] - B[:, 1]).min(1) < .018) & (p[:, 2] - .0086 < B[0, 2] + .003)
        for n, c in {"near35": dist < .035, "near35&target<.95open": (dist < .035) & (gt < .95 * op), "near35&err>.02": (dist < .035) & (e > .02), "near35&(closed|err>.03)": (dist < .035) & ((gt < .95 * op) | (e > .03)), "near35&err>.03": (dist < .035) & (e > .03)}.items():
            on = dg(ov & c.any(1)); s = C.setdefault(n, [np.zeros(len(g), bool), 0]); s[0] |= on; s[1] += (l & ~on).sum()
        ld |= l
    print(d.split("/")[-1], f"open {op:.3f} loaded {ld.mean():.3f}", *[f"{n}: {s[0].mean():.2f}/{s[1] / max(1, ld.sum()):.2f}" for n, s in C.items()])
