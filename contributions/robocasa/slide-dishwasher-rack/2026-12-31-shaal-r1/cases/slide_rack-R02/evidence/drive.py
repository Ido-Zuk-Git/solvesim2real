"""drive.py LOG_CURRENT LOG_878 OUT.md: the hand's drive (translation) for four plant/controller pairs, at the postures of LOG_CURRENT.
stiffness = kp*Lambda(controller's matrix), geometric mean of the 3 directions, N/m (force per metre of lag, hand held still).
response  = acceleration the plant gives / acceleration the controller asks for, mean of 3 directions, hand free (1 = exact)."""
import sys, numpy as np, mujoco, rlr_log
cur, pr, out = sys.argv[1:4]
lg = rlr_log.Log(cur); m = lg.model(); m2 = rlr_log.Log(pr).model()
J7 = [f"robot0_joint{i}" for i in range(1, 8)]; RES = np.diag([0, 0, 0, 0, .1, .5, .5]); KP = 150.
def setup(m): return m, mujoco.MjData(m), [m.joint(j).dofadr[0] for j in J7], [m.joint(j).qposadr[0] for j in J7], m.site("gripper0_right_grip_site").id
def mats(S, q):
    m, d, v, a, s = S; d.qpos[:] = m.qpos0; d.qpos[a] = q; mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, M, d.qM); J = np.zeros((3, m.nv)); mujoco.mj_jacSite(m, d, J, None, s)
    return M[np.ix_(v, v)], np.diag(m.dof_armature[v]), J[:, v]
A, B = setup(m), setup(m2); rows = {}
for k in np.linspace(0, len(lg.time) - 1, 60).astype(int):
    q = lg.qpos[k][A[3]]; M, a, J = mats(A, q); N, b, K = mats(B, q)
    def put(n, plant, ctrl, J):
        L = np.linalg.inv(J @ np.linalg.inv(ctrl) @ J.T)
        rows.setdefault(n, []).append((KP * np.linalg.det(L) ** (1 / 3), np.trace(J @ np.linalg.inv(plant) @ J.T @ L) / 3))
    put("current model, full matrix (as is)", M, M, J)
    put("current model, links only (correction)", M, M - a, J)
    put("current model, links + residual", M, M - a + RES, J)
    put("PR 878 model, full matrix", N, N, K)
    put("PR 878 model, links only", N, N - b, K)
    put("PR 878 model, links + residual (nearest to the real arm with deoxys)", N, N - b + RES, K)
    put("the same, if the real torque loop hides the rotors", N - b, N - b + RES, K)
t = "| plant and controller matrix | stiffness N/m: median (min - max) | response, free hand: median (min - max) |\n|---|---|---|\n"
for n, r in rows.items():
    r = np.array(r); f = lambda c, p: f"{np.median(r[:, c]):.{p}f} ({r[:, c].min():.{p}f} - {r[:, c].max():.{p}f})"
    t += f"| {n} | {f(0, 0)} | {f(1, 2)} |\n"
open(out, "w").write(t); print(t)
