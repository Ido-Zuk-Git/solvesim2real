"""Numbers for the return (review.md): sticking requirement from force + moment balance, mean friction coefficients,
pad friction ratio in the hold, logged finger slide rate, and the solver's regularisers at finger 1's pad contact.
usage: review_checks.py CASEDIR OUT.json   (reads evidence/forces_*.json and runs/as_is/log/seed_0001.*)"""
import json, sys, zlib, os, tempfile, numpy as np, mujoco
case, out = sys.argv[1], sys.argv[2]; res = {}
def mub(f): Np = f["pad_N"]; return (f["mu_pad"] * Np + f["mu_body"] * (f["N"] - Np)) / f["N"]
for name in ("as_is", "corrected"):
    A = json.load(open(f"{case}/evidence/forces_{name}.json"))
    R = [r for r in A if r["t"] >= 5.7 - 1e-9 and "finger1" in r and "finger2" in r]
    req = [(r["finger1"]["s_mm"] + r["finger2"]["s_mm"]) / (r["finger1"]["h_mm"] + r["finger2"]["h_mm"]) for r in R]
    i = int(np.argmax(req)); d = [r for r in A if abs(r["t"] - 11.0) < 1e-6][0]; f1, f2 = d["finger1"], d["finger2"]
    H = [r for r in A if r["t"] >= 8.85 - 1e-9 and "finger1" in r and "finger2" in r]
    pr = [r[k]["pad_ratio"] for r in H for k in ("finger1", "finger2")]
    res[name] = {
        "window": [R[0]["t"], R[-1]["t"]],
        "max_required_ratio": max(req), "t_of_max_required": R[i]["t"],
        "min_mubar": min(min(mub(r["finger1"]), mub(r["finger2"])) for r in R),
        "max_rel_dN": max(abs(r["finger1"]["N"] - r["finger2"]["N"]) / r["finger1"]["N"] for r in R),
        "max_rel_dT": max(abs(r["finger1"]["T_abs"] - r["finger2"]["T_abs"]) / r["finger1"]["T_abs"] for r in R),
        "max_abs_TN_minus_required": max(max(abs(r["finger1"]["T_over_N"] - q), abs(r["finger2"]["T_over_N"] - q)) for r, q in zip(R, req)),
        "hold_pad_ratio_range_t_ge_8.85": [min(pr), max(pr)],
        "at_11.0": {"N1": f1["N"], "N2": f2["N"], "T1": f1["T_abs"], "T2": f2["T_abs"], "s1": f1["s_mm"], "s2": f2["s_mm"],
                    "h1": f1["h_mm"], "h2": f2["h_mm"], "T_over_N": [f1["T_over_N"], f2["T_over_N"]],
                    "required_ratio": (f1["s_mm"] + f2["s_mm"]) / (f1["h_mm"] + f2["h_mm"]), "mubar": [mub(f1), mub(f2)],
                    "T1h": f1["T_abs"] * f1["h_mm"], "N1s1": f1["N"] * f1["s_mm"], "T2h": f2["T_abs"] * f2["h_mm"], "N2s2": f2["N"] * f2["s_mm"]}}
# finger slide rate (qpos[7]) and solver regularisers at t = 11.0 s, as is
base = f"{case}/runs/as_is/log/seed_0001"; z = np.load(base + ".npz"); meta = json.load(open(base + ".json")); t = z["time"]; q7 = z["qpos"][:, 7]
def rate(t0, t1):
    i = (t >= t0 - 1e-9) & (t <= t1 + 1e-9); p = np.polyfit(t[i], q7[i], 1); return {"t0": t0, "t1": t1, "fit_mm_s": p[0] * 1e3,
           "endpoints_mm_s": (q7[i][-1] - q7[i][0]) / (t[i][-1] - t[i][0]) * 1e3}
res["finger1_slide_rate"] = [rate(5.7, 8.85), rate(8.85, float(t[-2]))]
with tempfile.TemporaryDirectory() as td:
    p = os.path.join(td, "m.mjb"); open(p, "wb").write(zlib.decompress(open(base + ".mjb.gz", "rb").read()))
    m = mujoco.MjModel.from_binary_path(p)
dd = mujoco.MjData(m); j = int(np.argmin(abs(t - 11.0))); dd.qpos[:] = z["qpos"][j]; dd.qvel[:] = z["qvel"][j]; dd.time = t[j]
mujoco.mj_forward(m, dd)
gn = meta["names"]["geom"]; cube = gn.index("cube_g0"); pad = gn.index("gripper0_right_finger1_pad_collision")
rows = []
for c in range(dd.ncon):
    con = dd.contact[c]
    if {int(con.geom1), int(con.geom2)} == {cube, pad} and con.efc_address >= 0:
        a = con.efc_address; n = 2 * (con.dim - 1) if m.opt.cone == mujoco.mjtCone.mjCONE_PYRAMIDAL else con.dim
        rows.append({"dim": int(con.dim), "R": dd.efc_R[a:a + n].tolist(), "A_hat": dd.efc_diagApprox[a:a + n].tolist(),
                     "mu": con.friction.tolist()})
lo, hi = z["contact_offset"][j], z["contact_offset"][j + 1]
res["solver_at_11.0"] = {"t": float(t[j]), "impratio": float(m.opt.impratio), "cone_elliptic": bool(m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC),
                         "solver_newton": bool(m.opt.solver == mujoco.mjtSolver.mjSOL_NEWTON), "noslip_iterations": int(m.opt.noslip_iterations),
                         "ncon_recomputed": int(dd.ncon), "ncon_logged": int(hi - lo), "finger1_pad_contacts": rows}
for r in rows:
    r["R_n"] = r["R"][0]; r["R_friction"] = r["R"][1]; r["R_n_over_R_friction"] = r["R"][0] / r["R"][1]
    r["A_hat_n"] = r["A_hat"][0]; r["d_n"] = r["A_hat"][0] / (r["A_hat"][0] + r["R"][0])
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))
