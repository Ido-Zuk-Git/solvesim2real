"""scene_geometry.py OUT.json LOG T: where the arm's joints, the hand and the rack are at time T, in the plane in which joint 2 turns.

Plane coordinates: u is horizontal, away from the robot's back (the way the arm leans for q2 > 0), v is up; origin at joint 2. Metres.
"""
import json
import sys

import mujoco
import numpy as np
import rlr_log

out, log, T = sys.argv[1], sys.argv[2], float(sys.argv[3])
lg = rlr_log.Log(log)
m = lg.model()
d = mujoco.MjData(m)
k = int(np.argmin(np.abs(np.array(lg.time) - T)))
d.qpos[:] = lg.qpos[k]
d.qvel[:] = lg.qvel[k]
mujoco.mj_forward(m, d)
jid = {m.joint(i).name: i for i in range(m.njnt)}
bid = {m.body(i).name: i for i in range(m.nbody)}
J = [jid[f"robot0_joint{i}"] for i in range(1, 8)]
axis = d.xaxis[J[1]].copy()  # joint 2's axis, positive sense by the right-hand rule
up = np.array([0, 0, 1.0])
u = np.cross(axis, up)  # a positive turn about the axis moves the upper arm (up) towards axis x up
u /= np.linalg.norm(u)
o = d.xanchor[J[1]].copy()
pr = lambda p: [float((p - o) @ u), float((p - o) @ up), float((p - o) @ axis)]
rack = next(n for n in bid if n.endswith("rack1"))
rj = next(i for n, i in jid.items() if n.endswith("rack1_joint"))
dof = m.jnt_dofadr[J[1]]
elbow = d.xanchor[J[3]] - o
hand = bid["gripper0_right_right_gripper"]
g = lg.names["geom"]
F = np.zeros(3)  # force of the rack on the hand
touched = []  # every loaded contact between the robot and something else, with the logged force
for c in range(lg.contact_offset[k], lg.contact_offset[k + 1]):
    pair = [int(lg.contact_geom1[c]), int(lg.contact_geom2[c])]
    n = [m.body(m.geom_bodyid[i]).name for i in pair]
    robot = [x.startswith(("robot0", "gripper0")) for x in n]
    f = np.array(lg.contact_force[c][:3], float)
    if robot[0] == robot[1] or f[0] < 0.01:
        continue
    touched.append(dict(bodies=n, geoms=[g[i] for i in pair], normal_N=float(f[0]), tangential_N=float(np.hypot(f[1], f[2]))))
    if any(x.endswith("rack1") for x in n):
        w = np.array(lg.contact_frame[c], float).reshape(3, 3).T @ f
        F += w if robot[1] else -w
r = dict(
    t=float(lg.time[k]),
    q2_rad=float(lg.qpos[k][m.jnt_qposadr[J[1]]]),
    q_rad=[float(lg.qpos[k][m.jnt_qposadr[j]]) for j in J],
    joints_u_v_side_m=[pr(d.xanchor[j]) for j in J],
    hand_u_v_side_m=pr(d.xpos[hand]),
    fingertip_u_v_side_m=pr(d.xpos[bid["gripper0_right_finger_joint1_tip"]]),
    rack_u_v_side_m=pr(d.xpos[bid[rack]]),
    rack_slide_direction_u_v_side=[float(d.xaxis[rj] @ a) for a in (u, up, axis)],
    rack_geoms_u_v_side_m=[pr(d.geom_xpos[g]) for g in range(m.ngeom) if m.geom_bodyid[g] == bid[rack] and m.geom_contype[g]],
    force_on_hand_u_v_side_N=[float(F @ a) for a in (u, up, axis)],
    lean_of_line_shoulder_elbow_deg=float(np.degrees(np.arctan2(elbow @ u, elbow @ up))),
    robot_touches=touched,
    all_constraint_torques_Nm=float(lg.qfrc_constraint[k][dof]),
    motor_torque_Nm=float(lg.qfrc_actuator[k][dof]),
    bias_torque_Nm=float(lg.qfrc_bias[k][dof]),
    base_u_v_side_m=pr(d.xpos[bid["robot0_link0"]]),
    floor_v_m=float(-o[2]),
)
json.dump(r, open(out, "w"), indent=1)
print(json.dumps(r))
