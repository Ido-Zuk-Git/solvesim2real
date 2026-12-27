"""sag.py OUT.json RUN [RUN ...]: how far the untouched lever sinks under its own weight before the hand reaches it."""
import sys, json
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
out, res = sys.argv[1], {}
for run in sys.argv[2:]:
    g = rlr_log.Log(run); n = g.names; m = g.model(); pre = n["key_bodies"][0][:-6]
    j = m.joint(pre + "handle_joint"); d = j.dofadr[0]; q = g.qpos[:, n["qpos"].index(pre + "handle_joint")]; T = g.qpos[:, n["qpos"].index(pre + "handle_temp_joint")]
    body = np.array(g.meta["geom_body"]); hb = n["body"].index(pre + "handle")
    on = (body[g.contact_geom1] == hb) | (body[g.contact_geom2] == hb)
    row = int(np.searchsorted(g.contact_offset, np.where(on)[0][0], side="right") - 1)
    res[run] = {"t_touch": float(g.time[row]), "angle_start": float(q[0]), "angle_at_touch": float(q[row]), "tilt_at_touch": float(T[row]),
      "gravity_torque_Nm": float(-g.qfrc_bias[row // 2, d]), "invweight0": float(m.dof_invweight0[d]), "solref_friction": m.dof_solref[d].tolist(), "solimp_friction": m.dof_solimp[d].tolist(), "angle_max": float(q.max())}
    print(run, res[run])
json.dump(res, open(out, "w"), indent=1)
