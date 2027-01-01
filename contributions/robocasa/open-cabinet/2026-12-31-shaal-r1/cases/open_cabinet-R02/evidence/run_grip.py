"""Door, finger opening and the handle's place in the hand, every 0.05 s, from logged runs.
usage: run_grip.py OUT.json RUN [RUN ...]
Per row: t (s); door angles (deg, one per door); opening of the fingers (mm); gripper command (mm, target of finger 1);
depth u (mm) of the nearest handle bar's axis from the finger's end, towards the palm; v (mm) its offset along the closing
direction; tilt (deg) of the bar from the
finger's width, towards the finger's end and towards the closing direction; turn (deg) of a rectangular bar about its own length; N (N) sum of normal forces fingers-handle; z (mm from the finger's mount) where that force acts (force-weighted);
palm (N) normal force palm-handle; hand (mm) position of the grip point. Summary: share of the finger-handle normal
impulse by place along the finger, and the largest finger-handle and palm-handle force."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "sim/tools/lib")
import mujoco
import numpy as np
import rlr_log

TIP = 53.9


def series(run, dt=0.05):
    L = rlr_log.Log(run)
    m, N = L.model(), L.names
    d = mujoco.MjData(m)
    geom = [g or "" for g in N["geom"]]
    J = [N["joint"].index(j) for j in L.meta["door_joints"]]
    fj = [N["joint"].index("gripper0_right_finger_joint%d" % i) for i in (1, 2)]
    act = N["actuator"].index("gripper0_right_gripper_finger_joint1")
    fb = N["body"].index("gripper0_right_leftfinger")
    site = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "gripper0_right_grip_site")
    cab = L.meta["cabinet"]
    handle = {g for g, n in enumerate(geom) if n.startswith(cab) and "handle" in n}
    bars = [g for g in handle if m.geom_contype[g] and geom[g].endswith("_g1")]
    finger = {g for g, n in enumerate(geom) if n.startswith("gripper0_right_finger")}
    palm = geom.index("gripper0_right_hand_collision")
    rows, hist, top, toppalm = [], np.zeros(54), 0.0, 0.0
    for r in range(0, len(L.time), int(round(dt / 0.002))):
        d.qpos[:] = L.qpos[r]
        mujoco.mj_kinematics(m, d)
        R, p = d.xmat[fb].reshape(3, 3), d.xpos[fb]
        s, F, Z, P = L.contact_slice(r), 0.0, 0.0, 0.0
        for g1, g2, f, x in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s]):
            for a, b in ((g1, g2), (g2, g1)):
                if b in handle and a in finger:
                    z = 1e3 * float((x - p) @ R[:, 2])
                    F += abs(f[0])
                    Z += abs(f[0]) * z
                    hist[int(np.clip(z, 0, 53))] += abs(f[0]) * dt
                elif b in handle and a == palm:
                    P += abs(f[0])
        q = [L.qpos[r, N["jnt_qposadr"][j]] for j in fj]
        best = None
        for g in bars:  # the bar's axis where it crosses the plane of the fingers' motion
            ax = d.geom_xmat[g].reshape(3, 3)[:, 2]
            n = R[:, 0]
            if abs(ax @ n) < 0.5:
                continue
            half = m.geom_size[g, 2 if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX else 1]  # half length: third size of a box, second of a cylinder or capsule
            k = np.clip(((p - d.geom_xpos[g]) @ n) / (ax @ n), -half, half)
            e = d.geom_xpos[g] + k * ax - p
            mid = -1e3 * q[0] + 1e3 * (q[0] + q[1]) / 2
            c = (TIP - 1e3 * float(e @ R[:, 2]), 1e3 * float(e @ R[:, 1]) - mid, float(m.geom_size[g, 0]) * 1e3, *(float(np.degrees(np.arctan((ax @ R[:, a]) / (ax @ n)))) for a in (2, 1)),
                 float(np.degrees(np.arctan2(d.geom_xmat[g].reshape(3, 3)[:, 1] @ R[:, 1], d.geom_xmat[g].reshape(3, 3)[:, 1] @ R[:, 2]))))
            if best is None or abs(c[0] - 20) + abs(c[1]) < abs(best[0] - 20) + abs(best[1]):
                best = c
        top, toppalm = max(top, F), max(toppalm, P)
        rows.append(dict(t=round(float(L.time[r]), 3), door=[round(abs(float(np.degrees(L.qpos[r, N["jnt_qposadr"][j]]))), 2) for j in J],
                         opening=round(1e3 * (q[0] - q[1]), 2), command=round(1e3 * float(L.ctrl[r, act]), 1),
                         u=best and round(best[0], 1), v=best and round(best[1], 1), tilt=best and [round(best[3], 1), round(best[4], 1)], turn=best and round(best[5], 1), N=round(F, 1), z=round(Z / F, 1) if F else None, palm=round(P, 1),
                         hand=[round(1e3 * float(c), 1) for c in d.site_xpos[site]]))
    t = hist.sum() or 1
    band = lambda a, b: round(float(hist[a:b].sum() / t), 3)  # noqa: E731
    size = [round(1e3 * float(m.geom_size[g, 0]), 1) for g in bars]
    return dict(bar_radius_mm=sorted(set(size)), share_of_normal_impulse={"0-33": band(0, 33), "33-36": band(33, 36), "36-49": band(36, 49), "49-54": band(49, 54)},
                largest_finger_force_N=round(float(top), 1), largest_palm_force_N=round(float(toppalm), 1), rows=rows)


if __name__ == "__main__":
    out = {Path(r).name: series(r) for r in sys.argv[2:]}
    Path(sys.argv[1]).write_text(json.dumps(out).replace('{"t"', '\n{"t"'))
    for k, v in out.items():
        print(k, {a: b for a, b in v.items() if a != "rows"})
