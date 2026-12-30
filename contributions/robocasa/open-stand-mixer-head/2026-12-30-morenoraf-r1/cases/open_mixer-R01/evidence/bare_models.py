"""bare_models.py OUT.json: every RoboCasa stand mixer alone, no robot, no controller.  Does pressing the head-lock button change anything?
Each model is run twice for 1 s with the same torque on the head (gravity torque at the closed position + 3 N m), once with the button at
rest and once with the button held at the end of its travel.  Also lists what in the compiled model could couple the two joints."""
import glob, json, re, sys
import mujoco, numpy as np
res = {}
for f in sorted(glob.glob("downloads/robocasa-assets/fixtures/stand_mixers/*/model.xml")):
    m = mujoco.MjModel.from_xml_path(f); d = mujoco.MjData(m)
    h, b = m.joint("head_joint"), m.joint("button_head_lock_joint")
    qh, vh, qb, vb = m.jnt_qposadr[h.id], m.jnt_dofadr[h.id], m.jnt_qposadr[b.id], m.jnt_dofadr[b.id]
    end = m.jnt_range[b.id][1]; path = []
    for pressed in (0, 1):
        mujoco.mj_resetData(m, d); mujoco.mj_forward(m, d); tau = d.qfrc_bias[vh] + 3.0; q = []
        while d.time < 1.0:
            d.qpos[qb] = pressed * end; d.qvel[vb] = 0
            d.qfrc_applied[vh] = tau; mujoco.mj_step(m, d); q.append(np.degrees(d.qpos[qh]))
        path.append(np.array(q))
    slide = m.jnt_type[b.id] == mujoco.mjtJoint.mjJNT_SLIDE
    res[f.split("/")[-2]] = dict(kind="push button" if slide and end <= 0.01 else "lever", travel=("%.1f mm" % (1e3 * end)) if slide else "%.0f deg" % np.degrees(end),
        equality_constraints=int(m.neq), tendons=int(m.ntendon), head_deg_after_1s_button_at_rest=round(path[0][-1], 3), head_deg_after_1s_button_pressed=round(path[1][-1], 3),
        largest_difference_deg=float(np.abs(path[0] - path[1]).max()))
out = dict(models=res, push_buttons=sum(r["kind"] == "push button" for r in res.values()), levers=sorted(k for k, r in res.items() if r["kind"] == "lever"),
    models_with_any_coupling=sum(r["equality_constraints"] + r["tendons"] > 0 for r in res.values()), largest_difference_deg_push_buttons=max(r["largest_difference_deg"] for r in res.values() if r["kind"] == "push button"), largest_difference_deg=max(r["largest_difference_deg"] for r in res.values()),
    smallest_opening_deg_button_at_rest=min(r["head_deg_after_1s_button_at_rest"] for r in res.values()))
json.dump(out, open(sys.argv[1], "w"), indent=1)
print({k: v for k, v in out.items() if k != "models"})
