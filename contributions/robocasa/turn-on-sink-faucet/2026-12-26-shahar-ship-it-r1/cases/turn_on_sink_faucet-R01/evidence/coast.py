"""coast.py OUT.json AS_IS CORRECTED: how the lever moves on after the hand has let go of it for the last time before it stops.
Prediction with J, dry friction F and damping D: dv/dt = -(F + D v)/J, so t_stop = J/D ln(1 + D v0/F), and the angle it covers;
each run's own parameters, and the corrected parameters put into the as-is starting speed."""
import sys, json
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
def pred(J, F, D, v0):
    t = J / D * np.log(1 + D * v0 / F); return {"t_stop_s": float(t), "angle_rad": float(J / D * (v0 - F / D * np.log(1 + D * v0 / F)))}
out, res = sys.argv[1], {}
for lab, run in zip(("as_is", "corrected"), sys.argv[2:]):
    g = rlr_log.Log(run); n = g.names; m = g.model(); pre = n["key_bodies"][0][:-6]; d = m.joint(pre + "handle_joint").dofadr[0]
    q, v, t = g.qpos[:, n["qpos"].index(pre + "handle_joint")], g.qvel[:, d], g.time; body = np.array(g.meta["geom_body"]); hb = n["body"].index(pre + "handle")
    on = (body[g.contact_geom1] == hb) | (body[g.contact_geom2] == hb); st = np.unique(np.searchsorted(g.contact_offset, np.where(on)[0], side="right") - 1)
    force = np.zeros(len(t)); row = np.searchsorted(g.contact_offset, np.where(on)[0], side="right") - 1; np.add.at(force, row, g.contact_force[on][:, 0]); st = np.where(force > 0)[0]
    gaps = []; ends = [i for i, k in zip(st, [*st[1:], len(t)]) if k - i > 1]; nx = {i: k for i, k in zip(st, [*st[1:], len(t) - 1])}
    J, F, D = float(m.dof_M0[d]), float(m.dof_frictionloss[d]), float(m.dof_damping[d])
    for i in ends:
        a = i + 1; b = nx[i]
        if v[a] < .05: continue
        s = np.where(v[a:b + 1] < 1e-3)[0]; e = a + int(s[0]) if len(s) else b
        if t[b] - t[a] < 0.01: continue                       # contact flicker, not a release
        gaps.append({"t_release": float(t[a]), "angle_release": float(q[a]), "speed_release": float(v[a]), "free_time_s": float(t[e] - t[a]), "angle_gained": float(q[e] - q[a]), "stopped": bool(len(s)), "predicted": pred(J, F, D, float(v[a])), "predicted_with_real_values": pred(5.5e-4, .3, .05, float(v[a]))})
    res[lab] = {"J": J, "F": F, "D": D, "releases": gaps}
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))
