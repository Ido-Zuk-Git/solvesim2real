"""after_stop.py REPLAYSDIR DEMODIR OUT.md: how long the arm still moves after the recorded command has stopped, old and new gains.
A stop: the command of an arm moved more than 0.02 rad in one step, and then stays within 0.002 rad for at least 0.4 s."""
import sys
from pathlib import Path

import h5py
import numpy as np

d, demo, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
L = ["| task | gains | stops | largest joint error after 0.04 s: median (rad) | 0.12 s | 0.2 s | 0.4 s |", "|---|---|---|---|---|---|---|"]
for t in sorted({p.name.rsplit("-", 1)[0] for p in d.iterdir()}):
    f = h5py.File(demo / t / "arx_x5/data/episode_0000000.hdf5")
    for side, name in (("without", "old"), ("with", "new")):
        p = d / f"{t}-{side}" / "joints.npz"
        if not p.is_file():
            continue
        z, E = np.load(p), []
        for a in ("left", "right"):
            c = f[f"action/{a}_arm_joint_states"][:200].astype(float)
            q = z[f"{a}_arm"][9::10, :6]  # the angle at the end of each command
            n = min(len(c), len(q))
            for i in range(1, n - 10):
                if np.abs(c[i - 1] - c[i - 2 if i > 1 else 0]).max() > 0.02 and np.abs(c[i : i + 10] - c[i]).max() < 0.002:
                    E.append([np.abs(q[i + k] - c[i + k]).max() for k in (0, 2, 4, 9)])
        E = np.array(E)
        L.append(f"| {t} | {name} | {len(E)} | " + (" | ".join(f"{x:.4f}" for x in np.median(E, 0)) if len(E) else "- | - | - | -") + " |")
out.write_text("\n".join(L) + "\n")
print(out.read_text())
