"""Joint speeds of the benchmark's demonstrations: recorded on its real ARX X5 arms, and made in its simulator.
Usage: real_speed.py JOINTS.npz OUT.txt        (JOINTS.npz: the joint arrays only, cut out of the published HDF5 files)
       real_speed.py --cut OUT.npz FILE.hdf5 ...   (makes JOINTS.npz from the files)"""
import sys

import numpy as np

if sys.argv[1] == "--cut":
    import h5py

    d = {}
    for p in sys.argv[3:]:
        f = h5py.File(p)
        n = p.split("/")[-1].split(".")[0]
        for a in ("left", "right"):
            for k in ("action", "state"):
                d[f"{n}|{a}|{k}"] = f[f"{k}/{a}_arm_joint_states"][:].astype(np.float32)
        d[f"{n}|hz"] = np.asarray(f["additional_info/frequency"][()]).reshape(-1)[0]
    np.savez_compressed(sys.argv[2], **d)
    sys.exit()
z = np.load(sys.argv[1])
out = []
for n in sorted({k.split("|")[0] for k in z.files}):
    hz = float(z[f"{n}|hz"])
    for a in ("left", "right"):
        s, c = z[f"{n}|{a}|state"], z[f"{n}|{a}|action"]
        # speed over 3 samples, to be less sensitive to one bad sample
        v = np.abs(s[3:] - s[:-3]) * hz / 3
        out.append(f"{'simulated' if n.startswith('episode') else 'real     '} {n:20s} {a:5s} {hz:.0f} Hz  max speed joints 1-6 (rad/s) {v.max(0).round(2).tolist()}  max |action[k]-state[k+1]| {np.abs(c[:-1] - s[1:]).max():.1e} rad")
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("\n".join(out))
