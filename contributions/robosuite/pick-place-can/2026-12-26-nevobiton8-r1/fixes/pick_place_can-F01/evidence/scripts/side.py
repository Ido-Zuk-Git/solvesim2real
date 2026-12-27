"""side.py KEYDIR: scene metrics, energies, solver and largest contact force of the runs KEYDIR/{as_is,fixed,both}_{23,24}."""
import sys,json; sys.path.insert(0,"/work/ws/sim/tools/lib")
import numpy as np, rlr_log
for s in (23,24):
  for v in ("as_is","fixed","both"):
    d=f"{sys.argv[1]}/{v}_{s}"; m=json.load(open(d+"/run.json"))["scene_metrics"]; L=rlr_log.Log(d)
    e={k:(round(float(np.nanmax(np.abs(getattr(L,k)[:-1]))),3)) for k in L.meta["arrays"] if any(w in k for w in ("energy","warn","solver","niter"))}
    print(v,s,{k:m[k] for k in ("success","bin_margin_mm","can_lift_max_mm","slip_in_hand_mm","can_tilt_end_deg") if k in m}, e, "maxF",round(float(np.nanmax(L.contact_force[:,0])),1))
