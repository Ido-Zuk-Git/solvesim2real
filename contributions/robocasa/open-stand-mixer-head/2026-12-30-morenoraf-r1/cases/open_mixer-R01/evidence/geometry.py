"""geometry.py OUT.json RUN MEASURE.json: numbers of Figure 1 from the as-is log: lengths in the mixer's own frame (y to the rear, z up) at the time
of the largest hand torque on the still closed head, the inertia about the hinge, and outlines of the collision shapes in side view."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log
L = rlr_log.Log(sys.argv[2]); m = L.model(); M = json.load(open(sys.argv[3]))["as_is"]["largest_hand_torque_while_closed"]
i = int(np.argmin(abs(L.time - M["t"]))); d = mujoco.MjData(m); d.qpos[:] = L.qpos[i]
mujoco.mj_kinematics(m, d); mujoco.mj_comPos(m, d); mujoco.mj_crb(m, d)
r = next(b for b in range(m.nbody) if m.body(b).name.startswith("stand_mixer") and m.body(b).name.endswith("_main"))
j = next(k for k in range(m.njnt) if m.joint(k).name.startswith("stand_mixer") and m.joint(k).name.endswith("_head_joint"))
R = d.xmat[r].reshape(3, 3); loc = lambda p: R.T @ (np.array(p) - d.xpos[r]); O = loc(d.xanchor[j]); P = loc(M["point"]); F = R.T @ np.array(M["force_N"]); G = loc(d.subtree_com[m.jnt_bodyid[j]])
full = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, full, d.qM); v = m.jnt_dofadr[j]
mass = float(m.body_subtreemass[m.jnt_bodyid[j]]); shapes = []
for g in range(m.ngeom):
    n = m.body(m.geom_bodyid[g]).name
    if n.startswith("stand_mixer") and m.geom_group[g] == 0 and m.geom_contype[g]:
        X = R.T @ d.geom_xmat[g].reshape(3, 3); a = m.geom_aabb[g]; c = loc(d.geom_xpos[g]) + X @ a[:3]; h = np.abs(X) @ a[3:]
        shapes.append(dict(body=n, y=[c[1] - h[1], c[1] + h[1]], z=[c[2] - h[2], c[2] + h[2]]))
h, b = P[2] - O[2], O[1] - P[1]; dist = O[1] - G[1]
out = dict(t=M["t"], hinge=O.tolist(), hand_point=P.tolist(), F_back_N=float(F[1]), F_down_N=float(-F[2]), F_along_hinge_N=float(F[0]), h_m=float(h), b_m=float(b), torque_from_these_Nm=float(h * F[1] + b * F[2]),
    torque_from_all_contacts_Nm=M["torque_Nm"], head_mass_kg=mass, com=G.tolist(), d_m=float(dist), gravity_torque_mgd_Nm=mass * 9.81 * float(dist), gravity_torque_from_log_Nm=float(L.qfrc_bias[i, v]),
    inertia_kgm2=float(full[v, v]), whole_simulated_mixer_kg=float(m.body_subtreemass[r]), shapes=shapes)
json.dump(out, open(sys.argv[1], "w"), indent=1); print({k: v for k, v in out.items() if k != "shapes"})
