"""Side effects on the scene log: MuJoCo warnings, solver iterations, energy, ketchup and gripper-contact
quantities, as is vs fixed. Usage: $PY log_side.py RUN_AS_IS RUN_FIXED"""
import sys
import numpy as np
sys.path.insert(0, "<workspace>/sim/tools/lib")
import rlr_log as RL
for name, d in (("as is", sys.argv[1]), ("fixed", sys.argv[2])):
    lg = RL.Log(d)
    w = np.asarray(lg.warning_count)
    w_last = w[-1] if w.ndim > 1 else w
    it = np.asarray(lg.solver_niter)
    k = lg.names["key_bodies"].index("ketchup_1_main")
    z = lg.body_xpos[:, k, 2]
    print(f"{name}: warnings {dict(zip(lg.meta.get('warning_names', []) or [], np.asarray(w_last).tolist()))}; "
          f"solver_niter median {np.median(it):.0f}, max {it.max()}; kinetic energy max {np.max(lg.kinetic_energy):.3f} J; "
          f"ketchup z max {z.max():.3f} m; gripper opening min/max {np.min(lg.qpos[:,7]-lg.qpos[:,8]):.4f}/{np.max(lg.qpos[:,7]-lg.qpos[:,8]):.4f} m")
