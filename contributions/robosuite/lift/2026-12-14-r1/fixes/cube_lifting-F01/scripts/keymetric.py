"""Key measurement of cube_lifting-R01 from a run.py state log.
usage: keymetric.py RUNDIR [RUNDIR ...]  -> one JSON line per run
Cube rotation relative to the hand (angle of R_hand^T R_cube against its value at t0), at t = 5.7 s (grasp closed),
8.85 s (hold starts) and the end; mean rate over the hold; hand rotation over the hold (to show the hand is still);
cube height (run.json)."""
import json, sys, numpy as np

def quat2mat(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def ang(Ra, Rb):
    c = (np.trace(Ra.T @ Rb) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))

for run in sys.argv[1:]:
    seed = json.load(open(f"{run}/run.json"))["seed"]
    z = np.load(f"{run}/log/seed_{seed:04d}.npz"); meta = json.load(open(f"{run}/log/seed_{seed:04d}.json"))
    kb = meta["names"]["key_bodies"]; ic = [i for i, n in enumerate(kb) if "cube" in n][0]; ih = [i for i, n in enumerate(kb) if n.endswith("hand") or "eef" in n or n.endswith("right_hand")]
    ih = ih[0] if ih else len(kb) - 1
    t = z["time"]; q = z["body_xquat"]
    rel = lambda j: quat2mat(q[j, ih]).T @ quat2mat(q[j, ic])
    idx = lambda tt: int(np.argmin(np.abs(t - tt)))
    j57, j885, jend = idx(5.7), idx(8.85), len(t) - 1
    hold = [idx(x) for x in np.arange(8.85, t[-1], 0.05)]
    rots = [ang(rel(j885), rel(j)) for j in hold]
    out = {"run": run, "seed": seed, "t_end": float(t[jend]),
           "cube_rel_hand_rot_5.7_to_end_deg": ang(rel(j57), rel(jend)),
           "cube_rel_hand_rot_hold_deg": ang(rel(j885), rel(jend)),
           "cube_rel_hand_rate_hold_deg_s": ang(rel(j885), rel(jend)) / (t[jend] - t[j885]),
           "hand_rot_hold_deg": ang(quat2mat(q[j885, ih]), quat2mat(q[jend, ih])),
           "max_rel_rot_in_hold_deg": max(rots),
           "hand_body": kb[ih], "cube_height_mm": json.load(open(f"{run}/run.json"))["cube_height_mm"]}
    print(json.dumps(out))
