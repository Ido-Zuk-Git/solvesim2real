"""What the fix changes in the compiled model of a task: every field of MjModel, by joint/body/geom name. usage: model_diff.py AS_IS.pkl FIXED.pkl (from compare_models.py dump)"""
import pickle, sys, numpy as np
a, b = (pickle.load(open(p, "rb")) for p in sys.argv[1:3])
for s in a:
    A, B = a[s], b[s]; out = {}
    for k in A:
        if A[k].shape != B[k].shape: out[k] = "size %s -> %s" % (A[k].shape, B[k].shape)
        elif not np.array_equal(A[k], B[k], equal_nan=A[k].dtype.kind == "f"): out[k] = "%d of %d rows" % (int((A[k] != B[k]).reshape(len(A[k]) if A[k].ndim else 1, -1).any(1).sum()), len(A[k]) if A[k].ndim else 1)
    # rows that differ must belong to hinged doors
    dof = np.nonzero(A["dof_damping"] != B["dof_damping"])[0]; doors = set(A["dof_jntid"][dof].tolist())
    root = {int(A["jnt_bodyid"][j]) for j in doors}; sub = set(root)
    for i in range(int(A["nbody"])):
        if int(A["body_parentid"][i]) in sub: sub.add(i)
    up = set()
    for r in root:
        while r: up.add(r); r = int(A["body_parentid"][r])
    allowed = {"body_mass": sub, "body_inertia": sub, "body_ipos": sub, "body_iquat": sub, "body_subtreemass": sub | up | {0}, "body_invweight0": sub, "dof_damping": set(dof.tolist()), "dof_frictionloss": set(dof.tolist()), "dof_M0": set(dof.tolist()), "dof_invweight0": set(dof.tolist())}
    outside = [k for k, ok in allowed.items() if k in A and A[k].shape == B[k].shape and not set(np.nonzero((A[k] != B[k]).reshape(len(A[k]), -1).any(1))[0].tolist()) <= ok]
    print(s, "doors", len(doors), "| rows outside the doors:", outside or "none"); print("   ", {k: v for k, v in out.items() if k not in ("names",)})
