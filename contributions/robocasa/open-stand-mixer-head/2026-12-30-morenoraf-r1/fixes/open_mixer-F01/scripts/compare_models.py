"""compare_models.py RUN_A RUN_B: the compiled models of two logged runs, every array and size compared value by value."""
import sys, glob, zlib, gzip, os, mujoco, numpy as np
def load(d):
    b = open(glob.glob(d + "/log/*.mjb.gz")[0], "rb").read(); b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else zlib.decompress(b)
    return mujoco.MjModel.from_binary_path("m.mjb", {"m.mjb": b})
a, b = load(sys.argv[1]), load(sys.argv[2]); n, diff = 0, []
for k in dir(a):
    if k.startswith("_"): continue
    x, y = getattr(a, k), getattr(b, k)
    if isinstance(x, (np.ndarray, int, float, bytes)):
        n += 1
        x, y = np.asarray(x), np.asarray(y)
        if not (x.shape == y.shape and np.array_equal(x, y, equal_nan=x.dtype.kind == "f")): diff.append(k)
print(f"{n} arrays and sizes compared, different: {diff or 'none'}; neq {a.neq} / {b.neq}")
