"""page_numbers.py SPIN_AS_IS.csv SPIN_CORRECTED.csv RUN_AS_IS: every number of the page's equations."""
import math, sys; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
L = rlr_log.Log(sys.argv[3]); m = L.model(); j = m.joint("tool_joint0").id; v = m.jnt_dofadr[j]; d = mujoco.MjData(m); mujoco.mj_forward(m, d)
M = np.zeros((m.nv, m.nv)); mujoco.mj_fullM(m, M, d.qM); I, mass, c = float(M[v + 4, v + 4]), float(M[v, v]), float(m.dof_damping[v + 4])
w0 = 5.0; rho, Cd = 1.2, 1.28
part = lambda w, a, b: w * (b**4 - a**4) / 4
K = 2 * part(.030, 0, .040) + 2 * part(.0175, .040, .0825) + part(.035, .0825, .111) + part(.030, .0825, .1075)  # grip, bare handle, two rings taken as solid
ta = 0.5 * rho * Cd * K * w0**2; tc = c * w0; T = I / c
print(f"M {mass:.4f} kg  I {I:.4e} kg m2  c {c} Nms/rad"); print(f"K {K:.3e} m5; air torque at 5 rad/s {ta:.3e} Nm; spin lost to air per s {ta / I:.3f} rad/s = {100 * ta / I / w0:.1f} %/s")
print(f"real spin after 2 s, w0/(1+w0*b*t) with b = 0.5 rho Cd K / I: {w0 / (1 + w0 * 2 * 0.5 * rho * Cd * K / I):.3f} rad/s")
print(f"damping torque at 5 rad/s {tc:.3e} Nm; ratio to air {tc / ta:.1f}; T = I/c {T:.3f} s; 5 exp(-2/T) {w0 * math.exp(-2 / T):.4f}")
for f in sys.argv[1:3]:
    a = np.loadtxt(f, delimiter=",", skiprows=1); print(f.split("/")[-1], "spin at 0.5 s", np.interp(.5, a[:, 0], a[:, 1]).round(3), "at 2 s", a[-1, 1])
i0 = int(np.flatnonzero(L.phase >= 5)[0]); s = np.linalg.norm(L.qvel[:, v + 3:v + 6], axis=1); k = i0 + int(s[i0:].argmax()); G = mass * 9.81 * 0.0935
print(f"run: let go at {L.time[i0]:.2f} s, fastest spin {s[k]:.2f} rad/s at {L.time[k]:.2f} s, damping torque {c * s[k]:.2e} Nm; gravity torque about the ring with the handle level {G:.3f} Nm; ratio {100 * c * s[k] / G:.1f} %")
