"""lever_path.py RUN [STEP_S]: opening angle, sideways angle, hand torque direction of a logged run every STEP_S s, from the first contact on."""
import sys; sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
g = rlr_log.Log(sys.argv[1]); st = float(sys.argv[2]) if len(sys.argv) > 2 else .1; n = g.names; pre = n["key_bodies"][0][:-6]
q = g.qpos[:, n["qpos"].index(pre + "handle_joint")]; T = g.qpos[:, n["qpos"].index(pre + "handle_temp_joint")]
b = np.array(g.meta["geom_body"]); h = n["body"].index(pre + "handle"); on = (b[g.contact_geom1] == h) | (b[g.contact_geom2] == h)
F = np.zeros(len(q)); step = np.repeat(np.arange(len(q)), np.diff(g.contact_offset))[: len(on)]; np.add.at(F, step[on], g.contact_force[on][:, 0])
w = np.where(F > 0)[0]; print("contact", g.time[w[0]], "to", g.time[w[-1]], "end", g.time[-1], "angle max", q.max(), "sideways min/max", T.min(), T.max())
print("t open sideways normal_force"); k = max(1, int(st / (g.time[2] - g.time[1])))
for i in range(w[0], len(q), k): print(f"{g.time[i]:.2f} {q[i]:.3f} {T[i]:.3f} {F[i]:.1f}")
