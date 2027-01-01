"""modeldiff.py RUN_A RUN_B: every numeric array and option of the two compiled models of logged runs that differs."""
import sys; sys.path.insert(0, "sim/tools/lib")
import numpy as np, mujoco, rlr_log
A, B = (rlr_log.Log(d).model() for d in sys.argv[1:3]); o = mujoco.mj_name2id(A, mujoco.mjtObj.mjOBJ_BODY, "obj_main"); n = 0
for k in sorted(dir(A)):
    if k.startswith("_"): continue
    a, b = getattr(A, k), getattr(B, k)
    if isinstance(a, (int, float, bytes)): same = a == b; w = f"{a} {b}"
    elif isinstance(a, np.ndarray): same = a.shape == b.shape and np.array_equal(a, b); w = "rows " + str(sorted({int(i[0]) for i in np.argwhere(a != b)})[:8]) if not same and a.shape == b.shape else "shape"
    else: continue
    n += 1
    if not same: print(k, w)
for k in dir(A.opt):
    if not k.startswith("_") and isinstance(getattr(A.opt, k), (int, float, np.ndarray)) and not np.array_equal(getattr(A.opt, k), getattr(B.opt, k)): print("opt", k)
print(n, "fields compared; obj_main is body", o, "mass", A.body_mass[o], B.body_mass[o])
