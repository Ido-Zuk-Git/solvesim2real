"""Per-finger contact forces on the cube in the cube frame (x_c, y_c horizontal, z_c up), top view.
For each finger: N (normal, sum over its contacts), T (friction along the face tangent y_c), s (N-weighted offset of the
contacts along the face from the face centre, magnitude), h (distance from C to the face plane), pad share N_p, T_p,
pad ratio |T_p|/(mu_p N_p), pad slip speed v (along y_c), the misalignment psi (deg, cube face normal vs closing axis,
positive counter-clockwise seen from above) and omega (deg/s, about z_c).
usage: forces.py LOGPREFIX --times T ... [--series OUT.json]"""
import argparse, json, zlib, os, numpy as np, mujoco
ap = argparse.ArgumentParser(); ap.add_argument("log"); ap.add_argument("--times", nargs="*", type=float, default=[])
ap.add_argument("--series"); a = ap.parse_args(); base = a.log
z = np.load(base + ".npz"); meta = json.load(open(base + ".json")); gn = meta["names"]["geom"]
cube = gn.index("cube_g0"); t = z["time"]; q = z["qpos"]; off = z["contact_offset"]; hq = z["body_xquat"][:, 5]
F = {1: ("gripper0_right_finger1_pad_collision", "gripper0_right_finger1_collision"),
     2: ("gripper0_right_finger2_pad_collision", "gripper0_right_finger2_collision")}
def at(j):
    Rc = np.zeros(9); mujoco.mju_quat2Mat(Rc, q[j, 12:16]); Rc = Rc.reshape(3, 3); com = q[j, 9:12]
    Rh = np.zeros(9); mujoco.mju_quat2Mat(Rh, hq[j]); Rh = Rh.reshape(3, 3)
    yaw = np.degrees(np.arctan2((Rh.T @ Rc)[1, 0], (Rh.T @ Rc)[0, 0])); psi = ((180.0 - yaw + 90) % 180) - 90
    w = Rc.T @ (z["body_vel_ang"][j, 0] - z["body_vel_ang"][j, 5])
    out = {"t": float(t[j]), "psi_deg": float(psi), "omega_deg_s": float(np.degrees(w[2]))}
    for k, (pad, body) in F.items():
        acc = {"N": 0, "T": 0, "sN": 0, "hN": 0, "Np": 0, "Tp": 0, "mup": None, "v": [], "Nb": 0, "Tb": 0, "mub": None, "hb_ratio": []}
        for c in range(off[j], off[j + 1]):
            g1, g2 = z["contact_geom1"][c], z["contact_geom2"][c]
            if cube not in (g1, g2): continue
            o = gn[g2 if g1 == cube else g1]
            if o not in (pad, body): continue
            fr = z["contact_frame"][c].reshape(3, 3); f = z["contact_force"][c]
            Fw = fr.T @ f[:3] * (1 if g2 == cube else -1); Fc = Rc.T @ Fw; p = Rc.T @ (z["contact_pos"][c] - com)
            N = abs(Fc[0]); T = Fc[1]
            acc["N"] += N; acc["T"] += T; acc["sN"] += abs(p[1]) * N; acc["hN"] += abs(p[0]) * N
            mu = float(z["contact_friction"][c][0])
            if o == pad:
                acc["Np"] += f[0]; acc["Tp"] += np.hypot(f[1], f[2]); acc["mup"] = mu
                vc = Rc.T @ (fr.T @ z["contact_relvel"][c][:3]); acc["v"].append(abs(vc[1]))
            else:
                acc["Nb"] += f[0]; acc["Tb"] += np.hypot(f[1], f[2]); acc["mub"] = mu
        if acc["N"] == 0: continue
        out[f"finger{k}"] = {"N": acc["N"], "T_abs": abs(acc["T"]), "s_mm": acc["sN"] / acc["N"] * 1e3, "h_mm": acc["hN"] / acc["N"] * 1e3,
                             "s_over_h": acc["sN"] / acc["hN"], "T_over_N": abs(acc["T"]) / acc["N"],
                             "pad_N": float(acc["Np"]), "pad_ratio": float(acc["Tp"] / (acc["mup"] * acc["Np"])) if acc["Np"] else None,
                             "body_ratio": float(acc["Tb"] / (acc["mub"] * acc["Nb"])) if acc["Nb"] else None,
                             "pad_v_mm_s": float(np.mean(acc["v"]) * 1e3) if acc["v"] else None, "mu_pad": acc["mup"], "mu_body": acc["mub"]}
    return out
for T in a.times:
    print(json.dumps(at(int(np.argmin(abs(t - T)))), default=float))
if a.series:
    rows = [at(j) for j in range(0, len(t) - 1, 25)]
    json.dump(rows, open(a.series, "w"), default=float)
