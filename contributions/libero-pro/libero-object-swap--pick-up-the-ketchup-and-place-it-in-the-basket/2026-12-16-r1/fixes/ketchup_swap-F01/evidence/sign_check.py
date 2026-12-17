"""Sign convention of Franka's products of inertia: compare, per link, the off-diagonal elements of the official
tensor (both conventions) with the uniform-density tensor of the link's own collision mesh in the same frame
(about the official COM). Prints the correlation of the off-diagonals with the mesh tensor for each sign.
Usage: PYTHONPATH=<export> $PY sign_check.py franka_inertials.txt"""
import sys
import mujoco
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from frame_check import stripped
from robosuite.models.robots import Panda
rows = {}
for ln in open(sys.argv[1]):
    if ln.startswith("#") or not ln.strip():
        continue
    n, xyz, m, I = [x.strip() for x in ln.split("|")]
    xx, xy, xz, yy, yz, zz = map(float, I.split())
    rows[n] = (np.array(list(map(float, xyz.split()))), float(m), np.array([[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]]))
p = Panda()
mg = mujoco.MjModel.from_xml_string(stripped(p))
for n in ["link1", "link2", "link3", "link4", "link5", "link6", "link7"]:
    b = mujoco.mj_name2id(mg, mujoco.mjtObj.mjOBJ_BODY, "robot0_" + n)
    R = np.zeros(9); mujoco.mju_quat2Mat(R, mg.body_iquat[b]); R = R.reshape(3, 3)
    Ic = R @ np.diag(mg.body_inertia[b]) @ R.T          # mesh tensor about mesh COM
    com_mesh = mg.body_ipos[b]
    com, mass, If = rows[n]
    s = mg.body_mass[b]
    Ic = Ic * mass / s
    d = com_mesh - com                                   # parallel axis to the official COM
    Ic = Ic + mass * (d @ d * np.eye(3) - np.outer(d, d))
    off = lambda T: np.array([T[0, 1], T[0, 2], T[1, 2]])
    om = off(Ic)
    for sgn in (1, -1):
        of = sgn * off(If)
        c = float(of @ om / (np.linalg.norm(of) * np.linalg.norm(om)))
        print(f"{n} sign{sgn:+d} official off-diag {np.round(of,5)}  mesh {np.round(om,5)}  cos {c:+.2f}")
