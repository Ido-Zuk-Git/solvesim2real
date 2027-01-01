"""demos.py LAYOUT N OUT.csv : how deep the fingers go into the lid in the benchmark's own human demonstrations of one kitchen.

Every recorded state is put back into that demonstration's own model (no simulation, no controller of ours)."""
import csv, glob, gzip, json, os, re, sys
from pathlib import Path
import mujoco, numpy as np
RC = glob.glob(os.getcwd() + "/sim/companions/robocasa-*")[0] + "/robocasa/"; RS = os.getcwd() + "/sim/robosuite/robosuite/"
lay, N, rows = int(sys.argv[1]), int(sys.argv[2]), []
for e in sorted(Path("sim/demos/lerobot/extras").glob("episode_*")):
    if json.loads((e / "ep_meta.json").read_text())["layout_id"] != lay: continue
    x = gzip.open(e / "model.xml.gz").read().decode()
    x = re.sub(r"<texture\b[^>]*/>", "", x); x = re.sub(r"<material\b[^>]*/>", "", x); x = re.sub(r'\smaterial="[^"]*"', "", x)
    x = re.sub(r'file="[^"]*?/robocasa/(models/[^"]*)"', lambda k: 'file="%s"' % (RC + k[1]), x)
    x = re.sub(r'file="[^"]*?/robosuite/(models/[^"]*)"', lambda k: 'file="%s"' % (RS + k[1]), x)
    m = mujoco.MjModel.from_xml_string(x); d = mujoco.MjData(m); st = np.load(e / "states.npz")["states"]
    lid = next(b for b in range(m.nbody) if "auxiliary" in m.body(b).name and "blender" in m.body(b).name and m.body_dofnum[b] == 6)
    fing = np.array(["gripper0" in m.geom(i).name for i in range(m.ngeom)]); isl = m.geom_bodyid == lid
    j = [m.jnt_qposadr[m.joint(f"gripper0_right_finger_joint{i}").id] for i in (1, 2)]
    best, bopen, bt, bg = 0.0, 0.0, 0.0, ""
    lift0 = None
    for q in st[::2]:
        d.qpos[:] = q[1 : 1 + m.nq]; mujoco.mj_kinematics(m, d); 
        if lift0 is None: lift0 = d.xpos[lid][2]
        if np.abs(d.site_xpos[m.site("gripper0_right_grip_site").id] - d.xpos[lid]).max() > 0.15: continue
        mujoco.mj_comPos(m, d); mujoco.mj_collision(m, d); c = d.contact; n = d.ncon; a, b = c.geom1[:n], c.geom2[:n]
        k = (isl[a] & fing[b]) | (isl[b] & fing[a])
        if k.any() and -1e3 * c.dist[:n][k].min() > best:
            i = np.flatnonzero(k)[np.argmin(c.dist[:n][k])]; g = a[i] if isl[a[i]] else b[i]
            best = -1e3 * c.dist[i]; bopen = 1e3 * (d.qpos[j[0]] - d.qpos[j[1]]); bt = q[0]; bg = f"{2e3 * m.geom_size[g].min():.1f}"
    rows.append({"episode": e.name, "layout": lay, "lid_kg": round(float(m.body_mass[lid]), 4), "deepest_mm": round(best, 2),
                 "opening_then_mm": round(bopen, 1), "thickness_of_that_box_mm": bg, "time_s": round(bt, 2)})
    print(rows[-1], flush=True)
    if len(rows) == N: break
with open(sys.argv[3], "w", newline="") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
v = sorted(r["deepest_mm"] for r in rows); print("deepest: min %.1f median %.1f max %.1f mm, %d episodes" % (v[0], np.median(v), v[-1], len(v)))
