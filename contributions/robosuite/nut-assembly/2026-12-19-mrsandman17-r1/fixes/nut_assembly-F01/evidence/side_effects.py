"""Side effects of the fix on seed 0: as is vs fixed log.
Usage: $PY side_effects.py AS_IS_DIR FIXED_DIR OUT.txt"""
import sys
import numpy as np
sys.path.insert(0, "sim/tools/lib")
import rlr_log as RL
L = []
for name, d in (("as_is", sys.argv[1]), ("fixed", sys.argv[2])):
    lg = RL.Log(d); v = lg.step_valid.astype(bool); an = lg.names["actuator"]
    tau = lg.actuator_force[v][:, :7]
    L.append(f"[{name}] {d}")
    L.append("  peak |tau| per arm joint (N m): " + " ".join(f"{an[i]}={np.abs(tau[:, i]).max():.2f}" for i in range(7)))
    L.append(f"  warning_count total (last row, per type): {lg.warning_count[-1].tolist()}")
    L.append(f"  solver_niter max {int(lg.solver_niter[v].max())}, mean {lg.solver_niter[v].mean():.2f}")
    L.append(f"  kinetic energy max {lg.kinetic_energy.max():.4f} J; mech energy range [{lg.mech_energy.min():.4f}, {lg.mech_energy.max():.4f}] J")
    L.append(f"  min contact_dist {lg.contact_dist.min()*1000:.2f} mm; max |qvel| arm {np.abs(lg.qvel[:, :7]).max():.3f} rad/s")
    L.append(f"  arm actuator work (cum, last, J): {np.round(lg.actuator_work_cum[-1][:7], 3).tolist()}")
    L.append(f"  qpos/qvel finite: {bool(np.isfinite(lg.qpos).all() and np.isfinite(lg.qvel).all())}")
open(sys.argv[3], "w").write("\n".join(L) + "\n"); print("\n".join(L))
