"""grip.py RUN OUT.json: what carries the knob's turning torque in a logged run.
Contacts of one finger on the knob with the same normal (within 5 deg) in the same step are added up to one patch:
N = normal force, T = friction force (vector sum), M = its moment about the knob's axis (positive = towards off).
A patch is 'outside' a friction coefficient mu when T > mu N.  Only patches with N + T > 1 N are counted."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); g = L.names["geom"]; knob = L.names["key_bodies"][0]
nm = lambda b: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(b))
bid = [i for i in range(m.nbody) if nm(i) == knob][0]; jid = m.body_jntadr[bid]
kb = m.geom_bodyid
c1, c2 = kb[L.contact_geom1], kb[L.contact_geom2]; h = np.where((c1 == bid) | (c2 == bid))[0]
off = L.contact_offset; row = np.searchsorted(off, h, side="right") - 1
# joint axis and anchor in the world: the knob body is fixed to the static stove, so use a forward pass at the first state
d = mujoco.MjData(m); d.qpos[:] = L.qpos[0]; mujoco.mj_forward(m, d); ax, anc = d.xaxis[jid].copy(), d.xanchor[jid].copy()
t = L.time; q = L.knob_angle; w = np.gradient(q, t)
P = []   # t, finger, N, T, M_normal, M_friction, pad?
F = L.contact_force; FR = L.contact_frame.reshape(-1, 3, 3)
from collections import defaultdict
by = defaultdict(list)
for i, r in zip(h, row):
    other = L.contact_geom2[i] if c1[i] == bid else L.contact_geom1[i]; o = nm(kb[other])
    s = 1.0 if c2[i] == bid else -1.0        # force on the knob: +frame force on geom2
    n = s * FR[i, 0]; fn = F[i, 0] * n; ft = s * (F[i, 1] * FR[i, 1] + F[i, 2] * FR[i, 2])
    arm = L.contact_pos[i] - anc
    by[r].append((1 if ("left" in o or "joint1" in o) else 2 if ("right" in o or "joint2" in o) else 0, n, fn, ft, -np.dot(ax, np.cross(arm, fn)), -np.dot(ax, np.cross(arm, ft))))
for r, cs in by.items():
    used = [False] * len(cs)
    for a in range(len(cs)):
        if used[a]: continue
        G = [b for b in range(a, len(cs)) if not used[b] and cs[b][0] == cs[a][0] and np.dot(cs[b][1], cs[a][1]) > np.cos(np.radians(5))]
        for b in G: used[b] = True
        N = np.linalg.norm(sum(cs[b][2] for b in G)); T = np.linalg.norm(sum(cs[b][3] for b in G))
        P.append((r, cs[a][0], N, T, sum(cs[b][4] for b in G), sum(cs[b][5] for b in G)))
P = np.array(P); P = P[P[:, 2] + P[:, 3] > 1]
r = P[:, 0].astype(int); N, T, Mn, Mt = P[:, 2:].T; ratio = T / np.maximum(N, 1e-9)
turning = np.radians(-2) > w[r]           # the knob turns towards off at more than 2 deg/s
leddy = 6.159 * np.maximum(N, 1e-9) ** (.462 - 1)   # best of 12 pads, static: friction force = 6.159 N^0.462 (S2, Table II, cube 0 deg)
def share(mask, sel):
    return round(float(mask[sel].mean()), 3) if sel.any() else None
pos = np.maximum(Mt, 0) + 0.0; tot = np.maximum(Mn, 0).sum() + pos.sum()
dt = t[1] - t[0]
out = {"run": sys.argv[1], "knob": knob, "axis": ax.round(4).tolist(), "start_deg": float(np.degrees(q[0])), "end_deg": float(np.degrees(q[-1])), "t_end": float(t[-1]),
       "mu_logged": sorted(set(np.round(L.contact_friction[h][:, 0], 3).tolist())), "patches": int(len(P)),
       "ratio_median": float(np.median(ratio)), "ratio_p90": float(np.percentile(ratio, 90)), "ratio_max": float(ratio.max()),
       "while_turning": {"patches": int(turning.sum()), **{f"outside_{k}": share(ratio > k, turning) for k in (0.8, 1.2, 1.71)}, "outside_leddy_static": share(T > leddy * N, turning)},
       "share_of_positive_torque_from_patches_outside": {str(k): round(float((np.maximum(Mn + Mt, 0) * (ratio > k)).sum() / np.maximum(Mn + Mt, 0).sum()), 3) for k in (0.8, 1.2, 1.71)},
       "joint": {"armature": float(m.dof_armature[m.jnt_dofadr[jid]]), "frictionloss": float(m.dof_frictionloss[m.jnt_dofadr[jid]]), "damping": float(m.dof_damping[m.jnt_dofadr[jid]]),
                 "body_inertia_kgm2": m.body_inertia[bid].tolist(), "body_mass_kg": float(m.body_mass[bid])},
       "fastest_deg_s": float(np.degrees(w.min())), "contact_solref_used": sorted({tuple(np.round(x, 4)) for x in L.contact_solref[h].tolist()}), "contact_dim": sorted(set(L.contact_dim[h].tolist()))}
touched = np.zeros(len(t), bool); touched[list(by)] = True
free = ~touched
out["turned_while_untouched_deg"] = float(-np.degrees(np.sum(np.where(free[:-1], np.diff(q), 0))))
json.dump(out, open(sys.argv[2], "w"), indent=1); print(json.dumps(out, indent=1))
np.savez(sys.argv[2].replace(".json", ".npz"), P=P, t=t, q=q, demo=L.demo_knob_angle)
