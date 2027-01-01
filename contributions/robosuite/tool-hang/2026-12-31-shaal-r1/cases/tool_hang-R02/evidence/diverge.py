"""diverge.py RUN_A RUN_B: when the wrench's path in two runs first differs by 1e-6, 1e-4, 1e-3, 1e-2 m, and the phase there."""
import sys; sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
A, B = rlr_log.Log(sys.argv[1]), rlr_log.Log(sys.argv[2]); m = A.model(); q = m.jnt_qposadr[m.joint("tool_joint0").id]; v = m.jnt_dofadr[m.joint("tool_joint0").id]
n = min(len(A.time), len(B.time)); e = np.linalg.norm(A.qpos[:n, q:q + 3] - B.qpos[:n, q:q + 3], axis=1)
for x in (1e-6, 1e-4, 1e-3, 1e-2):
    k = np.flatnonzero(e > x)
    print(x, "never" if not len(k) else (round(float(A.time[k[0]]), 3), "s, phase", int(A.phase[k[0]]), "as-is spin", round(float(np.linalg.norm(A.qvel[k[0], v + 3:v + 6])), 3)))
