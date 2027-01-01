"""press.py RUN_DIR OUT.csv : press one real Panda finger model straight down on the rim of the lid of a logged run.

Only the lid (its compiled collision boxes, mass and contact numbers, read from the run's own model), a rigid table and the
finger's collision mesh.  No robot, no controller.  Prints the depth at rest for a set of forces, for the contact numbers of
the lid file and for the corrected ones, next to the elastic indentation of plastic and rubber: F (1 - nu^2) / (2 E a).
"""
import csv, json, sys
import mujoco, numpy as np
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL

log = RL.Log(sys.argv[1]); M = log.model(); rr = log.meta["run_result"]
lid = M.body(rr["lid_body"]).id
root = json.load(open(sys.argv[1] + "/run.json"))["export"]
mesh = f"{root}/robosuite/models/assets/grippers/meshes/panda_gripper/finger.stl"
B = [g for g in range(M.ngeom) if M.geom_bodyid[g] == lid and M.geom_contype[g]]
assert all(M.geom_type[g] == 6 for g in B)
f = lambda v: " ".join(f"{x:.9g}" for x in np.atleast_1d(v))
rim = max((g for g in B if M.geom_size[g][2] < 0.001), key=lambda g: M.geom_pos[g][0])  # the rim plate under finger 1
top = M.geom_pos[rim][2] + M.geom_size[rim][2]
low = min(M.geom_pos[g][2] - M.geom_size[g][2] for g in B)

def depth(force, solref, solimp, solmix, mass=None):
    k = (mass or M.body_mass[lid]) / M.body_mass[lid]
    geoms = "".join(f'<geom type="box" pos="{f(M.geom_pos[g])}" quat="{f(M.geom_quat[g])}" size="{f(M.geom_size[g])}" mass="0" '
                    f'condim="3" solref="{f(solref)}" solimp="{f(solimp)}" solmix="{solmix}" name="b{g}"/>' for g in B)
    # finger: meshes point along +z from the hand; turned over so that the tip points down, inner face at x = 39.6 mm
    x = f"""<mujoco><option timestep="0.002" cone="elliptic" impratio="20"/><compiler angle="radian" inertiagrouprange="5 5" balanceinertia="true"/>
<asset><mesh name="fin" file="{mesh}"/></asset><worldbody>
<geom type="plane" size="1 1 .1"/>
<body name="lid" pos="0 0 {-low}"><joint name="up" type="slide" axis="0 0 1"/><inertial pos="{f(M.body_ipos[lid])}" mass="{M.body_mass[lid]*k}" diaginertia="{f(M.body_inertia[lid]*k)}" quat="{f(M.body_iquat[lid])}"/>{geoms}</body>
<body name="finger" pos="0 0 {-low + top + 0.0545}"><joint name="z" type="slide" axis="0 0 1" damping="60"/><inertial pos="0 0 0" mass="3" diaginertia=".01 .01 .01"/>
<geom name="f1" type="mesh" mesh="fin" euler="3.14159265 0 -1.57079633" solref="0.02 1" friction="1 0.005 0.0001" condim="4" pos="0.0396 0 0"/>
<geom name="f2" type="mesh" mesh="fin" euler="3.14159265 0 1.57079633" solref="0.02 1" friction="1 0.005 0.0001" condim="4" pos="-0.0396 0 0"/>
</body></worldbody></mujoco>"""
    m = mujoco.MjModel.from_xml_string(x); d = mujoco.MjData(m)
    for i in range(2500):  # the force rises over 2 s, then stays for 3 s
        d.qfrc_applied[1] = -2 * force * min(1.0, i / 1000) + 3 * 9.81
        mujoco.mj_step(m, d)
    best, fn, w = 0.0, 0.0, np.zeros(6)
    for i in range(d.ncon):
        n = {m.geom(d.contact.geom1[i]).name, m.geom(d.contact.geom2[i]).name}
        if n & {"f1"} and any(a.startswith("b") for a in n):
            mujoco.mj_contactForce(m, d, i, w); fn += w[0]; best = max(best, -1e3 * d.contact.dist[i])
    z = d.geom_xpos[m.geom('f1').id]
    return best, fn, abs(d.qvel[1])

A = (M.geom_solref[rim], M.geom_solimp[rim], 1.0)
H = ([0.004, 1.0], [0.95, 0.99, 0.001, 0.5, 2], 1000.0)
D = ([0.02, 1.0], [0.9, 0.95, 0.001, 0.5, 2], 1.0)
E = {"plastic": (1.4e9, 0.35), "rubber": (0.01e9, 0.5)}  # Pa: the softest plastic and rubber of S4; Poisson ratio: estimate
a = 0.005  # m, radius of the pressed patch: estimate, the finger covers 7.5 mm x 20 mm of the rim
rows = []
for F in (5, 10, 15, 20, 25, 30, 50, 70):
    r = {"force_per_finger_N": F}
    for n, c in (("as_is", A), ("mujoco_default", D), ("corrected", H)):
        p, fn, v = depth(F, *c); r[n + "_mm"] = round(float(p), 3)
        if abs(fn - F) > 0.05 * F or v > 1e-4: r[n + "_mm"] = 'through'  # the finger is not at rest on the rim: it went past the plate
    for n, (e, nu) in E.items():
        r[n + "_mm"] = round(1e3 * F * (1 - nu**2) / (2 * e * a), 5)
    rows.append(r); print(r, flush=True)
with open(sys.argv[2], "w", newline="") as fo:
    w = csv.DictWriter(fo, rows[0]); w.writeheader(); w.writerows(rows)
print("rim plate thickness mm", 2e3 * M.geom_size[rim][2], "lid mass kg", M.body_mass[lid], "contact numbers of the file", *A)
