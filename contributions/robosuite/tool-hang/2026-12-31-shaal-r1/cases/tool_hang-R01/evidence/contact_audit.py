"""contact_audit.py RUNDIR...: per run, rod-in-wall depth over time, contact work, stand slide, and the order of events."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log

def audit(D):
    L = rlr_log.Log(D); n = L.names["geom"]; t = np.array(L.time); T = len(t); h = t[1] - t[0]
    is_ = lambda p: np.array([x.startswith(p) for x in n])
    wall, frame, tool, hand = is_("stand_wall"), is_("frame"), is_("tool"), np.array(["gripper" in x for x in n])
    a, b = np.array(L.contact_geom1), np.array(L.contact_geom2)
    f = np.array(L.contact_force)[:, :3]; v = np.array(L.contact_relvel); d = -1e3 * np.array(L.contact_dist)
    row = np.repeat(np.arange(T), np.diff(np.array(L.contact_offset)))
    act = np.array(L.contact_force)[:, 0] > 0
    def pair(x, y): return ((x[a] & y[b]) | (x[b] & y[a])) & act
    k = pair(wall, frame)
    depth = np.zeros(T); np.maximum.at(depth, row[k], d[k])
    N = np.bincount(row[k], f[k, 0], T)
    W = np.cumsum(np.bincount(row[k], (f[k] * v[k]).sum(1), T) * h)
    held = np.bincount(row[pair(hand, frame)], minlength=T) > 0
    ph = np.array(L.phase); first = lambda c: float(t[np.argmax(c)]) if c.any() else None
    lost = (ph == 1) & ~held
    s = np.array(L.body_xpos)[:, 0, :2]; m = json.load(open(D + "/run.json"))["scene_metrics"]
    up = W - np.minimum.accumulate(W)
    return dict(run=D.split("/")[-1], success=m["success"], assembled=m["frame_assembled"], depth_insert=round(depth[ph <= 2].max(), 2),
        depth_max=round(depth.max(), 2), t_depth_1mm=first(depth > 1), phase_depth_1mm=int(ph[np.argmax(depth > 1)]) if (depth > 1).any() else None, t_grip_lost=first(lost & (t > t[np.argmax(ph == 1)] + 1)), N_max=round(N.max()),
        work_J=round(W[-1], 3), max_energy_gain_J=round(up.max(), 4), t_gain_20mJ=first(up > 0.02), phase_gain=int(ph[np.argmax(up)]), slide_mm=round(1e3 * np.linalg.norm(s - s[0], axis=1).max(), 1))

if __name__ == "__main__":
    for D in sys.argv[1:]: print(json.dumps(audit(D)))
