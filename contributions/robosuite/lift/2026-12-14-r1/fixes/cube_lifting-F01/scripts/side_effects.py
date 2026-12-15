"""Side effects (F4) on the scene log of a run: solver warnings, solver iterations, contacts, penetration and
friction-cone use of the cube contacts, and the mechanical energy in the hold.
usage: side_effects.py RUNDIR [RUNDIR...]   (run.py runs with log)"""
import json
import sys

import numpy as np

for run in sys.argv[1:]:
    logs = json.load(open(f"{run}/run.json"))["logs"]
    z = dict(np.load(logs["npz"]))
    meta = json.load(open(logs["json"]))
    t = z["time"]
    names = meta["names"]["geom"]
    cube = np.array([i for i, n in enumerate(names) if n and "cube" in n])
    hold = t >= 8.85
    off = z["contact_offset"]
    row = np.repeat(np.arange(len(off) - 1), np.diff(off))  # log row of each contact
    sel = (t[row] >= 5.7) & (np.isin(z["contact_geom1"], cube) | np.isin(z["contact_geom2"], cube))
    f = z["contact_force"][sel]
    mu = z["contact_friction"][sel][:, 0]
    loaded = f[:, 0] > 1.0  # loaded contacts (normal force > 1 N): the pads
    ratios = np.hypot(f[loaded, 1], f[loaded, 2]) / (mu[loaded] * f[loaded, 0])
    pen = -z["contact_dist"][sel]
    e = z["mech_energy"][hold]
    out = dict(
        run=run,
        warnings_final=z["warning_count"][-1].tolist(),
        solver_niter_mean_max_after_5_7s=[float(z["solver_niter"][t >= 5.7].mean()), int(z["solver_niter"][t >= 5.7].max())],
        ncon_min_max_after_5_7s=[int(z["ncon"][t >= 5.7].min()), int(z["ncon"][t >= 5.7].max())],
        cube_contact_friction_ratio_fn_gt_1N_max_median=[float(np.max(ratios)), float(np.median(ratios))],
        cube_contact_penetration_mm_max=float(np.max(pen) * 1000),
        mech_energy_hold_J_first_last_maxdev=[float(e[0]), float(e[-1]), float(np.max(np.abs(e - e[0])))],
    )
    print(json.dumps(out))
