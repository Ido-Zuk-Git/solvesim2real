"""franka.py OLD_RUN NEW_RUN OUT.txt: the support arm's joints in play_tic_tac_toe with the old and the new X5 gains.  The task starts
the Franka's fixed motion when the X5 arms are back at their start pose, so the comparison is also made with the start aligned."""
import sys

import numpy as np

a, b = (np.load(f"{p}/joints.npz")["support_arm0"] for p in sys.argv[1:3])
d = np.abs(a - b).max(1)
k = int(np.argmax(d > 0)) if d.any() else len(d)
best = min(range(-100, 101, 10), key=lambda s: np.abs(a[200:-200] - b[200 + s : len(b) - 200 + s]).max())
u, v = a[200:-200], b[200 + best : len(b) - 200 + best]
L = [f"steps compared {len(a)}; bit-identical for the first {k} physics steps ({k * 0.004:.2f} s), until the Franka starts to move",
     f"start of its motion shifted by {best} physics steps with the new gains",
     f"with the start aligned: largest joint difference {np.abs(u - v).max():.2e} (rad; m for the fingers), {int((u == v).all(1).sum())} of {len(u)} steps bit-identical; range of motion of its largest joint {np.ptp(a, 0).max():.3f} rad"]
open(sys.argv[3], "w").write("\n".join(L) + "\n")
print("\n".join(L))
