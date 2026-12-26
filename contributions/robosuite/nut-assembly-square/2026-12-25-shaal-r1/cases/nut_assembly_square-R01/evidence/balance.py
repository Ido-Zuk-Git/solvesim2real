"""balance.py OUT.json RUN_DIR T : every torque on the nut about the pads' axis at time T, the peg's resultant force and its arm, and the drawing data of Figure 1."""
import sys, json; sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
out, run, times = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
lg = rlr_log.Log(run); nm = lg.names; g = nm["geom"]; kg = nm["key_geoms"]; kb = nm["key_bodies"]; res = []
for t in times:
    j = int(np.argmin(abs(lg.time - t))); p = [kg.index(f"gripper0_right_finger{k}_pad_collision") for k in (1, 2)]
    O = lg.geom_xpos[j, p[0]]; A = lg.geom_xmat[j, p[0]].reshape(3, 3); n = A[:, 1]; D = {}
    for i in range(*lg.contact_slice(j).indices(10**9)):
        a, b = g[lg.contact_geom1[i]] or "peg", g[lg.contact_geom2[i]] or "peg"
        if "SquareNut" not in a + b: continue
        s = 1 if "SquareNut" in b else -1; o = a if s == 1 else b; fr = lg.contact_frame[i].reshape(3, 3); f = lg.contact_force[i]
        k = "peg" if o == "peg" or o.startswith("mjOBJ") else o.replace("gripper0_right_", "").replace("_collision", ""); F = s * fr.T @ f[:3]
        e = D.setdefault(k, {"N": 0, "F": np.zeros(3), "M_forces": 0, "M_twist": 0, "points": 0, "pos": np.zeros(3)})
        e["N"] += f[0]; e["F"] += F; e["M_forces"] += n @ np.cross(lg.contact_pos[i] - O, F); e["M_twist"] += n @ fr[0] * s * f[3]; e["points"] += 1; e["pos"] += f[0] * lg.contact_pos[i]
    for e in D.values(): e["pos"] = e["pos"] / max(e["N"], 1e-9); 
    P = D.get("peg"); Fp = np.linalg.norm(P["F"] - n * (n @ P["F"])) if P else 0
    d = {"t": float(lg.time[j]), "sum": sum(e["M_forces"] + e["M_twist"] for e in D.values()), "peg_force_in_plane": Fp, "peg_arm_mm": abs(P["M_forces"]) / Fp * 1e3 if P else None,
         "pad_centre": O, "pad_axes": A, "pad2_centre": lg.geom_xpos[j, p[1]], "nut_pos": lg.body_xpos[j, 0], "nut_quat": lg.body_xquat[j, 0], "hand": lg.body_xpos[j, 6], "parts": D}
    res.append(json.loads(json.dumps(d, default=lambda x: np.round(x, 5).tolist() if hasattr(x, "tolist") else float(x))))
json.dump(res, open(out, "w"), indent=1)
for d in res: print(f"t={d['t']:.3f} sum={d['sum']:+.4f} F={d['peg_force_in_plane']:.1f} arm={d['peg_arm_mm']}", {k: (round(e['N'], 1), round(e['M_forces'], 3), round(e['M_twist'], 3)) for k, e in d['parts'].items()})
