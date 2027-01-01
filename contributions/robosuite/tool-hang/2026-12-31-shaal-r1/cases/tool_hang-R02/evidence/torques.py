"""torques.py RUN: after the wrench is let go, the damping torque on it beside gravity's torque about the ring (M g r cos slope), 0.25 s rows."""
import sys; sys.path.insert(0, "sim/tools/lib")
import numpy as np, rlr_log
L = rlr_log.Log(sys.argv[1]); m = L.model(); v = m.jnt_dofadr[m.joint("tool_joint0").id]; q = m.jnt_qposadr[m.joint("tool_joint0").id]
c = m.dof_damping[v + 3]; i0 = int(np.flatnonzero(L.phase >= 5)[0]); M = float(m.body_subtreemass[m.body("tool_root").id])
w = np.linalg.norm(L.qvel[:, v + 3:v + 6], axis=1); tail = slice(i0, None)
print(sys.argv[1], "damping", c, "let go at", round(float(L.time[i0]), 2), "s; peak spin after", round(float(w[tail].max()), 2), "rad/s; peak 0.0005*spin", f"{0.0005 * w[tail].max():.2e} Nm; M g r = {M * 9.81 * 0.0935:.3f} Nm")
for j in range(i0, len(L.time), 125):
    print(f"t {L.time[j]:.2f} height {1e3 * (L.qpos[j, q + 2] - 0.8):.1f} mm spin {w[j]:.3f} rad/s")
