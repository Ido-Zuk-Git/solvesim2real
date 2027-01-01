"""figure_data.py RUN_CORRECTED OUT.json T: the scene at time T in the stand's frame (mm), and the numbers of the page's equations."""
import json, sys
sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
def R(q):
    M = np.zeros(9); mujoco.mju_quat2Mat(M, q); return M.reshape(3, 3)
L = rlr_log.Log(sys.argv[1]); T = float(sys.argv[3]); j = int(np.argmin(abs(np.array(L.time) - T))); p, q = L.body_xpos[j], L.body_xquat[j]; Rs, Rf = R(q[0]), R(q[1])
pt = lambda v: (1e3 * (Rs.T @ (p[1] + Rf @ np.array(v) - p[0])) + [0, 0, 80]).round(2).tolist()  # height above the table
x = 0.04375; o = {"time": T, "tip": pt([x, 0, -.13445]), "cone_top": pt([x, 0, -.1154]), "cyl_top": pt([x, 0, -.09]), "rod_top": pt([x, 0, .09]), "bar_end": pt([-.0475, 0, .08625]), "stub_top": pt([-.04375, 0, .102]), "grip_lo": pt([x, 0, .05625 - .0031 - .03175]), "grip_hi": pt([x, 0, .05625 - .0031 + .03175])}
V = {}
for g, r, mf, Ts in (("as_is", 500, .02895495, .02), ("corrected", 7850, .13708332, .004)):
    ms, d = 8.76, .998; me = mf * ms / (mf + ms); V[g] = dict(m_f=mf, m_e=round(me, 5), k_N_per_mm=round(1e-3 * me / ((1 - d) * Ts**2), 1))
V["ratio"] = round(V["corrected"]["k_N_per_mm"] / V["as_is"]["k_N_per_mm"], 1); V["k_wall_N_per_mm"] = 16 * 200000 * 10 * 1**3 / 10**3
V["depth_5N_as_is_mm"] = round(5 / V["as_is"]["k_N_per_mm"], 3); V["depth_5N_corrected_mm"] = round(5 / V["corrected"]["k_N_per_mm"], 5); V["depth_5N_wall_mm"] = 5 / V["k_wall_N_per_mm"]
V["metal_cm3"] = round(28.95495 / .5 - 2.54 * 2.54 * 6.35, 2); V["foam_cm3"] = round(2.54 * 2.54 * 6.35, 2)
o["equations"] = V; json.dump(o, open(sys.argv[2], "w"), indent=1); print(json.dumps(o, indent=1))
