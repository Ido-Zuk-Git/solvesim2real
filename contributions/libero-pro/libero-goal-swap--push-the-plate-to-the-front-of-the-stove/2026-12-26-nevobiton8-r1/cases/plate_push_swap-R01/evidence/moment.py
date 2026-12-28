"""moment.py RUN_DIR T --out FILE.json : one instant, top view in the hand's axes (s = slide axis, + opens finger 1; n = horizontal, across it).
Positions in mm relative to the hand's centre; forces of the plate on each finger in N (contacts summed)."""
import argparse, json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("t", type=float); ap.add_argument("--out", required=True); a = ap.parse_args()
L = rlr_log.Log(a.run); j = int(round(a.t / 0.002)); kb = L.names["key_bodies"]; b = lambda n: kb.index(n)
w, x, y, z = L.body_xquat[j, b("gripper0_right_leftfinger")]
s = np.array([2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)]); n = np.cross([0, 0, 1.0], s); n /= np.linalg.norm(n)
o = np.array(L.body_xpos[j, b("gripper0_right_eef")]); loc = lambda p: [round(float((p - o) @ s) * 1e3, 2), round(float((p - o) @ n) * 1e3, 2)]
out = {"t": float(L.time[j]), "q1": round(float(L.qpos[j, 7]) * 1e3, 2), "q2": round(float(-L.qpos[j, 8]) * 1e3, 2), "v1_mm_s": round(float(L.qvel[j, 7]) * 1e3, 3), "v2_mm_s": round(float(-L.qvel[j, 8]) * 1e3, 3),
       "motor1": round(float(L.actuator_force[j, 7]), 3), "motor2": round(float(-L.actuator_force[j, 8]), 3), "slide_axis_world": s.round(3).tolist(),
       "finger1_origin": loc(L.body_xpos[j, b("gripper0_right_leftfinger")]), "finger2_origin": loc(L.body_xpos[j, b("gripper0_right_rightfinger")]),
       "tip1": loc(L.body_xpos[j, b("gripper0_right_finger_joint1_tip")]), "tip2": loc(L.body_xpos[j, b("gripper0_right_finger_joint2_tip")]),
       "plate": loc(L.body_xpos[j, b("plate_1_main")]), "bowl": loc(L.body_xpos[j, b("akita_black_bowl_1_main")]), "contacts": []}
out["goal_waypoint_dir"] = [round(float(v), 3) for v in ((lambda d: d / np.linalg.norm(d))(np.array([-0.09, 0.06]) - np.asarray(L.body_xpos[j, b("plate_1_main")])[:2]))]
d = np.array(out["goal_waypoint_dir"] + [0.0]); out["push_dir_sn"] = [round(float(d @ s), 3), round(float(d @ n), 3)]
N = L.names["geom"]; c = L.contact_slice(j); tot = {1: np.zeros(3), 2: np.zeros(3)}
for g1, g2, p, f, fr in zip(L.contact_geom1[c], L.contact_geom2[c], L.contact_pos[c], L.contact_force[c], L.contact_frame[c]):
    a1, a2 = N[g1] or "", N[g2] or ""; F = f[:3] @ fr.reshape(3, 3)
    for k in (1, 2):
        if f"finger{k}_" in a1 or f"finger{k}_" in a2:
            F_f = F if f"finger{k}_" in a2 else -F; tot[k] += F_f
            out["contacts"].append({"finger": k, "with": a1 if f"finger{k}_" in a2 else a2, "pos": loc(p), "z_mm": round(float(p[2]) * 1e3, 1), "F_sn": [round(float(F_f @ s), 2), round(float(F_f @ n), 2)], "Fz": round(float(F_f[2]), 2)})
out["F1_closing"] = round(float(-tot[1] @ s), 3); out["F2_closing"] = round(float(tot[2] @ s), 3)
out["F1_sn"] = [round(float(tot[1] @ v), 2) for v in (s, n)]; out["F2_sn"] = [round(float(tot[2] @ v), 2) for v in (s, n)]
m = L.model()
for g in ("gripper0_right_finger1_pad_collision", "gripper0_right_finger1_collision", "plate_1_g0"):
    try: out["size_" + g] = m.geom(g).size.round(4).tolist()
    except KeyError: pass
i = m.joint("gripper0_right_finger_joint1").id; out["joint1"] = {"range": m.jnt_range[i].tolist(), "damping": float(m.dof_damping[m.jnt_dofadr[i]]), "frictionloss": float(m.dof_frictionloss[m.jnt_dofadr[i]]), "armature": float(m.dof_armature[m.jnt_dofadr[i]])}
out["neq"] = int(m.neq); out["actuator_kp"] = float(m.actuator_gainprm[-1][0]); out["forcerange"] = m.actuator_forcerange[-1].tolist(); out["ctrl"] = [float(v) for v in L.ctrl[j, 7:9]]
json.dump(out, open(a.out, "w"), indent=1); print(json.dumps(out))
