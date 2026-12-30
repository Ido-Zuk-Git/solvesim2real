"""slip_table.py LABEL=RUN,RUN... ...   per run and in all: nuts fastened, nuts on their bolts at the end, slips (descent beyond turning, seen from above so that it also holds for a nut lying upside down, of >= 2 mm in 0.2 s), seconds on the bolt unpushed / pushed > 20 N and slip in them, unpushed releases slipping >= 1 mm"""
import json, sys, numpy as np
def run(d):
    r = json.load(open(d + "/run.json")); D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); t = Z["time"]; o = dict(fast=r["scene_metrics"]["nuts_fastened"], on_end=0, slips=0, s_free=0., mm_free=0., s_push=0., mm_push=0., rel=0, rel_slip=0, err=len(r["physx_errors"]))
    for i in range(3):
        P = Z[f"nut{i}_pose"]; b = np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q = P[:, 3:]; z = 8.6 - 1000 * (P[:, 2] - b[2]); yaw = np.degrees(np.unwrap(np.arctan2(2*(q[:,0]*q[:,1]+q[:,2]*q[:,3]),1-2*(q[:,1]**2+q[:,2]**2)))); rr = 1000 * np.hypot(*(P[:, :2] - b[:2]).T); e = z + yaw / 120; F = Z["nut_contact"][:, i]; dn = -F[:, 2:6, 2].sum(1); f = F[:, 2:6, 3].sum(1)
        on = (rr < 4) & (z > 1.5) & (z < 45); o["on_end"] += bool(on[-1]); s = np.where(on[50:] & on[:-50], e[50:] - e[:-50], 0); k = 0
        while k < len(s):
            if s[k] >= 2: o["slips"] += 1; k += int(np.argmax(s[k:k + 50])) + 50
            else: k += 1
        for k in range(0, len(t) - 50, 50):
            if ((rr[k:k + 51] < 3) & (z[k:k + 51] > 1.8) & (F[k:k + 51, 1, 3] > 0)).all():
                m = dn[k:k + 50].mean(); n = "free" if m < 1 else "push" if m > 20 else None
                if n: o["s_" + n] += .2; o["mm_" + n] += e[k + 50] - e[k]
        free = (f == 0) & (rr < 5) & (z > .5) & (z < 45) & (F[:, 1, 3] > 0); g = np.flatnonzero(np.diff(np.r_[0, free.astype(int), 0]))
        for a, c in zip(g[::2], g[1::2]):
            if c - a >= 50 and (dn[max(0, a - 75):a].max() if a else 0) < 50: o["rel"] += 1; o["rel_slip"] += (e[c - 1] - e[a]) >= 1
    return o
H = None
for a in sys.argv[1:]:
    lab, R = a.split("=", 1); T = {}
    for d in R.split(","):
        try: o = run(d)
        except Exception as x: print("| %s | %s FAILED %s" % (lab, d, x)); continue
        if H is None: H = list(o); print("| version | run | nuts fastened | on bolt at end | slips >= 2 mm | s unpushed | mm slip in them | s pushed > 20 N | mm slip in them | unpushed releases | of them slipping >= 1 mm | PhysX errors |\n|" + "---|" * 12)
        print("| %s | %s | " % (lab, d.split("/")[-1]) + " | ".join(f"{v:.1f}" if isinstance(v, float) else str(v) for v in o.values()) + " |")
        for k, v in o.items(): T[k] = T.get(k, 0) + v
    print("| **%s** | **all** | " % lab + " | ".join(f"**{v:.1f}**" if isinstance(v, float) else f"**{v}**" for v in T.values()) + " |")
