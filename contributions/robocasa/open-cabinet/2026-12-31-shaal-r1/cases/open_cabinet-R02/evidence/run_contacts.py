"""Where the handle bar touches the closed fingers, and who carries the load when the hand is told to open, from a logged run.
usage: run_contacts.py OUT.json RUN [RUN ...]
Finger frame: x across the finger's width, y along the closing direction, z from the finger's mount to its end (mm).
"grip", at 6.9 s: u (depth of the bar's axis in the fingers' middle plane, from their end), e (the bar's middle from the grip plane,
positive toward finger 2), phi (lean of the bar in the plane of x and z, deg), phi_y (its lean along the closing direction, deg),
opening, every finger-handle contact; with the real finger shape also eq. (2b) of the page with these numbers, and
"law": eq. (2b) against the log, 6.6 to 7.5 s.
"load", at 8.1 s and at the largest finger-handle force: normal force (N) of each finger and the palm on the handle and on the door."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, "sim/tools/lib")
import mujoco
import numpy as np
import rlr_log
from opening_law import L as LEN
from opening_law import s_real


def half_width(z):  # of the finger with the real shape (make_diffs.py): 10.5 mm at the root, 9 mm at the fingertip
    return 10.5 - 1.5 * min(1.0, max(0.0, (z - 19) / 17))


def eq2b(a, b, u, e, phi):
    """-> opening, d (half width of the finger where the bar touches), z_e, s(z_e); the bar reaches deepest at the finger's edge"""
    t, c = math.tan(math.radians(phi)), math.cos(math.radians(phi))
    d = 9.0
    for _ in range(20):
        ze = LEN - u + d * t + b / c
        d = half_width(ze)
    s = float(s_real(ze))
    return dict(d=round(d, 2), z_e=round(ze, 2), s=round(s, 2), w=round(2 * (a + e - s), 2))


def contacts(run):
    L = rlr_log.Log(run)
    m, N = L.model(), L.names
    d = mujoco.MjData(m)
    G = [g or "" for g in N["geom"]]
    Q = [N["jnt_qposadr"][N["joint"].index("gripper0_right_finger_joint%d" % i)] for i in (1, 2)]
    F = [N["body"].index("gripper0_right_%sfinger" % k) for k in ("left", "right")]
    cab = L.meta["cabinet"]
    g = [i for i, n in enumerate(G) if n.startswith(cab) and n.endswith("handle_g1") and m.geom_contype[i]][0]
    a, b = (1e3 * float(x) for x in m.geom_size[g, :2])

    def place(t):
        k = int(np.argmin(abs(L.time - t)))
        d.qpos[:] = L.qpos[k]
        mujoco.mj_kinematics(m, d)
        R, p = d.xmat[F[0]].reshape(3, 3), d.xpos[F[0]]
        c, ax = 1e3 * R.T @ (d.geom_xpos[g] - p), R.T @ d.geom_xmat[g].reshape(3, 3)[:, 2]
        q = [1e3 * float(L.qpos[k, j]) for j in Q]
        o = c - c[0] / ax[0] * ax  # the bar's axis in the fingers' middle plane
        return k, dict(t=round(float(L.time[k]), 3), opening=round(q[0] - q[1], 2), u=round(LEN - float(o[2]), 2), e=round(-float(o[1]) - (q[0] - q[1]) / 2, 2),
                       phi=round(math.degrees(math.atan(abs(ax[2] / ax[0]))), 1), phi_y=round(math.degrees(math.atan(abs(ax[1] / ax[0]))), 1),
                       deeper_side_x=-1 if ax[2] / ax[0] < 0 else 1, deeper_side_in_world=[round(float(v), 2) for v in R[:, 0] * (-1 if ax[2] / ax[0] < 0 else 1)]), R, p

    def rows(k):
        s = L.contact_slice(k)
        for g1, g2, f, x, fr in zip(L.contact_geom1[s], L.contact_geom2[s], L.contact_force[s], L.contact_pos[s], L.contact_frame[s]):
            for i, j, sign in ((g1, g2, 1), (g2, g1, -1)):
                if G[i].startswith("gripper0_right") and G[j].startswith(cab) and f[0] > 0:
                    yield G[i][len("gripper0_right_"):], "handle" if "handle" in G[j] else "door", float(f[0]), x, sign * np.asarray(fr).reshape(-1)[:3]

    def load(k):
        o = {}
        for who, on, f, _, _ in rows(k):
            key = "%s on %s" % (who.split("_")[0].replace("finger", "finger "), on)
            o[key] = round(o.get(key, 0) + f, 1)
        return dict(t=round(float(L.time[k]), 3), **o)

    k, grip, R, p = place(6.9)
    grip["bar_half_width_a"], grip["bar_half_depth_b"] = round(a, 2), round(b, 2)
    grip["contacts"] = [dict(finger=w, N=round(f, 1), at=[round(float(v), 2) for v in 1e3 * R.T @ (x - p)]) for w, on, f, x, _ in rows(k) if on == "handle"]
    real = "gripper0_right_finger2_2_collision" in G  # the corrected finger
    if real:
        grip["eq_2b"] = eq2b(a, b, grip["u"], grip["e"], grip["phi"])
    law = []
    for t in np.arange(6.6, 7.51, 0.1) if real else ():
        q = place(t)[1]
        law.append(dict(t=q["t"], eq_2b=eq2b(a, b, q["u"], q["e"], q["phi"])["w"], log=q["opening"]))
    peak = max(range(0, len(L.time)), key=lambda r: sum(f for w, on, f, _, _ in rows(r) if on == "handle" and w.startswith("finger")))
    k, _, R, p = place(8.1)
    hold = [dict(finger=w, N=round(f, 1), at=[round(float(v), 1) for v in 1e3 * R.T @ (x - p)], normal=[round(float(v), 2) for v in R.T @ n]) for w, on, f, x, n in rows(k) if on == "handle"]
    return dict(grip=grip, law=law, load=[load(k), load(peak)], contacts_at_8_1=hold)


if __name__ == "__main__":
    out = {Path(r).name: contacts(r) for r in sys.argv[2:]}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
