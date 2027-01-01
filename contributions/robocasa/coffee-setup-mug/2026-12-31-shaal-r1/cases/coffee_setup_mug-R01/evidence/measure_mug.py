"""measure_mug.py OUT.json LABEL=RUN_DIR [LABEL=RUN_DIR ...]: mug mass, pinch, lever arm, load torque, tilt from logs.
lever = horizontal distance from the grasp point (force-weighted centre of the finger contacts) to the mug's centre of mass.
turn = rotation of the mug relative to the hand since 0.7 s after the close command."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import mujoco, numpy as np, rlr_log

def rot(q):
    R = np.empty(9); mujoco.mju_quat2Mat(R, np.asarray(q, float)); return R.reshape(3, 3)

out, runs = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
res, curves = {}, {}
for label, d in runs:
    L = rlr_log.Log(d); m = L.model(); r = json.load(open(d + "/run.json")); sm = r["scene_metrics"]
    kb = L.names["key_bodies"]; o = kb.index("obj_main"); h = kb.index("gripper0_right_right_gripper")
    b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); mass = float(m.body_mass[b])
    ng = m.ngeom; mug = {g for g in range(ng) if m.geom_bodyid[g] == b}
    fin = {g: (1 if "finger1" in m.geom(g).name else 2) for g in range(ng) if "finger" in (m.geom(g).name or "") and "collision" in m.geom(g).name}
    t0 = 0.5  # the log's clock at the start of the episode
    tc, to = t0 + sm["t_close_s"], t0 + sm["t_open_s"]
    idx = [i for i in range(0, len(L.time) - 1, 10) if tc - 0.5 <= L.time[i] <= to + 1.5]
    i0 = int(np.searchsorted(L.time, tc + 0.7)); R0 = rot(L.body_xquat[i0, h]).T @ rot(L.body_xquat[i0, o])
    rows = []
    for i in idx:
        s = L.contact_slice(i); N = [0.0, 0.0]; P = np.zeros(3); others = 0.0
        for a, c, f, p in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s]):
            if (a in mug) == (c in mug): continue
            k = c if a in mug else a
            if k in fin: N[fin[k] - 1] += f[0]; P += f[0] * p
            else: others += f[0]
        lev = np.nan
        if min(N) > 0.05: lev = float(np.linalg.norm((L.body_xipos[i, o] - P / sum(N))[:2]))
        R = rot(L.body_xquat[i, h]).T @ rot(L.body_xquat[i, o])
        turn = np.degrees(np.arccos(np.clip((np.trace(R0.T @ R) - 1) / 2, -1, 1)))
        tilt = np.degrees(np.arccos(np.clip(rot(L.body_xquat[i, o])[2, 2], -1, 1)))
        rows.append([L.time[i], N[0], N[1], lev, mass * 9.81 * lev, turn, tilt, L.body_xpos[i, o, 2], others])
    A = np.array(rows, float); curves[label] = A
    held = (A[:, 0] > tc + 0.7) & (A[:, 0] < to) & (A[:, 1] > .05) & (A[:, 2] > .05) & (A[:, 8] < 0.01)
    H = A[held]; q = lambda x: [round(float(v), 4) for v in np.nanpercentile(x, [0, 50, 100])]
    res[label] = dict(seed=r["seed"], mug=sm["mug"], mass_kg=round(mass, 5), weight_N=round(mass * 9.81, 4), success=sm["success"],
        t_close_log_s=tc, t_open_log_s=to, rows_held_free=int(held.sum()),
        held_min_median_max=dict(N_finger1_N=q(H[:, 1]), N_finger2_N=q(H[:, 2]), lever_m=q(H[:, 3]), load_torque_Nm=q(H[:, 4])) if len(H) else None,
        turn_in_hand_deg_at_open=round(float(A[A[:, 0] <= to][-1, 5]), 1), max_turn_in_hand_deg=round(float(np.nanmax(A[(A[:, 0] >= tc + .7) & (A[:, 0] <= to), 5])), 1),
        final={k: sm[k] for k in ("mug_place_xy_mm", "mug_tilt_deg", "mug_max_slip_in_hand_mm")})
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))
np.savez(out.replace(".json", ".npz"), **curves)
