"""slip.py RUN T OUT.json: does each finger slide on the knob?  From the log, contacts of the finger pads and bodies on the knob.
Slip speed = relative velocity of the two bodies at the contact point with the part along the contact normal removed.
Per finger and step: N, T = sums of the sizes over its contacts; slip = mean over its contacts.
'At the limit' = a contact whose friction is at least 0.99 of mu x normal force (mu as logged); contacts with N + T > 1 N."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); T0 = float(sys.argv[2]); o = L.contact_offset
bid = [i for i in range(m.nbody) if m.body(i).name == L.names["key_bodies"][0]][0]
d = mujoco.MjData(m); dt = float(L.time[1] - L.time[0]); rows = []
def vel(g, p):
    J = np.zeros((3, m.nv)); mujoco.mj_jac(m, d, J, None, p, int(m.geom_bodyid[g])); return J @ d.qvel
for j in range(len(L.time)):
    idx = [i for i in range(o[j], o[j+1]) if bid in (m.geom_bodyid[L.contact_geom1[i]], m.geom_bodyid[L.contact_geom2[i]])]
    if not idx: continue
    d.qpos[:] = L.qpos[j]; d.qvel[:] = L.qvel[j]; mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d)
    for i in idx:
        a, b = L.contact_geom1[i], L.contact_geom2[i]; name = L.names["geom"][b if m.geom_bodyid[a] == bid else a]
        k = 1 if "finger1" in name else 2 if "finger2" in name else 0
        n = L.contact_frame[i].reshape(3, 3)[0]; p = np.array(L.contact_pos[i], float); v = vel(b, p) - vel(a, p); v = v - n * (n @ v)
        F = L.contact_force[i]; rows.append((j, k, F[0], np.hypot(F[1], F[2]), 1e3 * np.linalg.norm(v), L.contact_friction[i][0]))
R = np.array(rows); j0 = int(np.argmin(abs(L.time - T0))); out = {"run": sys.argv[1], "t": float(L.time[j0]), "fingers": {}}
for k in sorted(set(R[:, 1].astype(int))):
    a = R[R[:, 1] == k]; s = a[a[:, 2] + a[:, 3] > 1]
    if not len(s): continue
    lim = s[:, 3] >= .99 * s[:, 5] * s[:, 2]; q = a[a[:, 0] == j0]
    out["fingers"]["finger%d" % k if k else "other"] = {
        "at_t": {"N": q[:, 2].sum(), "T_sum_of_sizes": q[:, 3].sum(), "ratio_per_contact": (q[:, 3] / np.maximum(q[:, 2], 1e-9)).round(2).tolist(), "slip_mm_s": q[:, 4].round(2).tolist()} if len(q) else None,
        "contacts": len(s), "share_at_limit": float(lim.mean()),
        "slip_median_mm_s_at_limit": float(np.median(s[lim, 4])) if lim.any() else None, "slip_median_mm_s_inside": float(np.median(s[~lim, 4])) if (~lim).any() else None,
        "slip_path_mm": float(sum(s[s[:, 0] == j, 4].mean() for j in np.unique(s[:, 0])) * dt)}
json.dump(out, open(sys.argv[3], "w"), indent=1); print(json.dumps(out, indent=1))
