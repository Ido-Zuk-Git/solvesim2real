"""same_state.py RUN T OUT.json: the as-is state at time T, stepped once with the logged commands, the knob's contact changed.
Cases: 100 as is; 1.71 and 0.8 with the contact settings of demo.diff; 0.8 with the coefficient alone; 100 with those settings.
No controller acts between the two: same positions, velocities and motor commands.  Then 0.1 s with the commands held."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
L = rlr_log.Log(sys.argv[1]); T = float(sys.argv[2]); j = int(np.argmin(abs(L.time - T))); m = L.model()
nm = lambda b: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(b)); bid = [i for i in range(m.nbody) if nm(i) == L.names["key_bodies"][0]][0]; dof = m.jnt_dofadr[m.body_jntadr[bid]]
G = [g for g in range(m.ngeom) if m.geom_bodyid[g] == bid]; fr0 = m.geom_friction.copy(); pr0 = m.geom_priority.copy(); cd0 = m.geom_condim.copy(); sr0 = m.geom_solref.copy(); out = {"t": float(L.time[j]), "logged_finger_forces": None}
def forces(d):
    r = {}
    for i in range(d.ncon):
        c = d.contact[i]; b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
        if bid not in (b1, b2) or c.efc_address < 0: continue
        o = nm(b2 if b1 == bid else b1); k = "finger1" if ("left" in o or "joint1" in o) else "finger2"
        F = np.zeros(6); mujoco.mj_contactForce(m, d, i, F); R = c.frame.reshape(3, 3); s = 1. if b2 == bid else -1.
        a = r.setdefault(k, [0., np.zeros(3)]); a[0] += F[0]; a[1] = a[1] + s*(F[1]*R[1] + F[2]*R[2])
    return {k: {"N": float(a[0]), "T": float(np.linalg.norm(a[1])), "along_axis_out": float(-a[1][1])} for k, a in r.items()}
for mu, carry in ((100, 0), (1.71, 1), (.8, 1), (.8, 0), (100, 1)):
    m.geom_friction[:] = fr0; m.geom_priority[:] = pr0; m.geom_condim[:] = cd0; m.geom_solref[:] = sr0
    if mu != 100: m.geom_friction[G, 0] = mu; m.geom_priority[G] = 1  # priority: otherwise the pads' larger coefficient is used
    if carry: m.geom_friction[G, 1:] = [.005, .0001]; m.geom_priority[G] = 1; m.geom_condim[G] = 4; m.geom_solref[G] = [.015, .75]
    tag = f"mu_{mu:g}" + ("_coefficient_only" if mu == .8 and not carry else "_settings_only" if mu == 100 and carry else "")
    d = mujoco.MjData(m); d.qpos[:] = L.qpos[j]; d.qvel[:] = L.qvel[j]; d.ctrl[:] = L.ctrl[j]; d.time = L.time[j]
    if m.na: d.act[:] = L.act[j]
    mujoco.mj_forward(m, d); a = forces(d); q0 = d.qpos[m.jnt_qposadr[m.body_jntadr[bid]]]
    for _ in range(50): mujoco.mj_step(m, d)
    out[tag] = {"forces": a, "knob_turned_in_0.1s_deg": float(np.degrees(q0 - d.qpos[m.jnt_qposadr[m.body_jntadr[bid]]]))}
json.dump(out, open(sys.argv[3], "w"), indent=1); print(json.dumps(out, indent=1))
