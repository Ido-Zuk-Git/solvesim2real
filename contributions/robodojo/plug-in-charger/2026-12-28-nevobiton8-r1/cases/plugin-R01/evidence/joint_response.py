"""Inertia that each joint of the X5 moves, and the response of its position servo with three sets of gains.
Usage: joint_response.py URDF RUN ARM PHASE OUT.txt   (the arm's pose is that of RUN's log at the end of PHASE)
One joint moving alone: I q'' = Kp (q* - q) - Kd q'.  I = diagonal of the mass matrix (URDF masses) + armature 0.01 kg m2 (x5.py:44)."""
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np

urdf, run, arm, phase, dst = sys.argv[1:]
GAINS = {
    "as shipped": ([4400.0] * 6, [40.0] * 6),
    "ARX library": ([150, 150, 150, 50, 25, 10], [1, 1, 1, 0.8, 0.8, 1]),
    "motor maximum (500, 5)": ([500.0] * 6, [5.0] * 6),
}


def rpy(v):
    r, p, y = v
    c, s = np.cos, np.sin
    return (np.array([[c(y), -s(y), 0], [s(y), c(y), 0], [0, 0, 1]]) @ np.array([[c(p), 0, s(p)], [0, 1, 0], [-s(p), 0, c(p)]])
            @ np.array([[1, 0, 0], [0, c(r), -s(r)], [0, s(r), c(r)]]))


def turn(k, a):
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


vec = lambda s: np.array([float(x) for x in s.split()])
root = ET.parse(urdf).getroot()
links = {l.get("name"): l for l in root.findall("link")}
z = np.load(f"{run}/log/state.npz")
k = np.where(z["phase"] == phase)[0][-1]
q = {f"joint{i + 1}": float(z[f"{arm}_qpos"][k, i]) for i in range(8)}
pose, axes, order = {"base_link": (np.eye(3), np.zeros(3))}, {}, []
todo = root.findall("joint")
while todo:
    n = len(todo)
    for j in list(todo):
        par, ch = j.find("parent").get("link"), j.find("child").get("link")
        if par not in pose:
            continue
        o = j.find("origin")
        R0, p0 = pose[par]
        p = p0 + R0 @ vec(o.get("xyz"))
        R = R0 @ rpy(vec(o.get("rpy") or "0 0 0"))
        if j.get("type") != "fixed":
            ax = vec(j.find("axis").get("xyz"))
            axes[j.get("name")] = (R @ ax, p.copy(), j.get("type"))
            if j.get("type") == "prismatic":
                p = p + R @ ax * q.get(j.get("name"), 0)
            else:
                R = R @ turn(ax, q.get(j.get("name"), 0))
        pose[ch] = (R, p)
        order.append((j.get("name"), par, ch))
        todo.remove(j)
    if len(todo) == n:
        break
child = {}
for name, par, ch in order:
    child.setdefault(par, []).append(ch)
below = lambda l: [l] + [x for c in child.get(l, []) for x in below(c)]
I = []
for i in range(6):
    u, p, _ = axes[f"joint{i + 1}"]
    tot = 0.01
    for l in below([c for n, _, c in order if n == f"joint{i + 1}"][0]):
        e = links[l].find("inertial")
        if e is None:
            continue
        R, o = pose[l]
        m = float(e.find("mass").get("value"))
        io = e.find("origin")
        c = o + R @ vec(io.get("xyz"))
        Ri = R @ rpy(vec(io.get("rpy") or "0 0 0"))
        t = e.find("inertia")
        g = lambda a: float(t.get(a))
        J = np.array([[g("ixx"), g("ixy"), g("ixz")], [g("ixy"), g("iyy"), g("iyz")], [g("ixz"), g("iyz"), g("izz")]])
        r = c - p
        tot += u @ Ri @ J @ Ri.T @ u + m * (r @ r - (r @ u) ** 2)
    I.append(tot)
I = np.array(I)
out = [f"pose: {run}, {arm} arm, end of {phase}, q = {[round(q[f'joint{i + 1}'], 3) for i in range(6)]}", f"I (kg m2), joints 1-6: {I.round(4).tolist()}"]
for n, (kp, kd) in GAINS.items():
    kp, kd = np.array(kp, float), np.array(kd, float)
    w, ze = np.sqrt(kp / I), kd / (2 * np.sqrt(kp * I))
    slow = np.where(ze < 1, 2 * I / kd, 1 / (w * (ze - np.sqrt(np.maximum(ze**2 - 1, 0)))))
    out += [f"{n}: damping ratio {ze.round(3).tolist()}; frequency (Hz) {(w / 2 / np.pi).round(2).tolist()}; "
            f"time in which an error falls to 37 % (s) {slow.round(4).tolist()}"]
open(dst, "w").write("\n".join(out) + "\n")
print("\n".join(out))
