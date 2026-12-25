"""gap.py LOGDIR...: free gap between the two pad (and fingertip) boxes of each hand, from the logged geometry"""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL
for f in sys.argv[1:]:
    L=RL.Log(f); m=L.model(); G=L.names["key_geoms"]; Q=L.names["qpos"]; r=L.meta["run_result"]
    print(f,"success",r["success"],"t_close",r["t_close_s"])
    J=[i for i in range(m.njnt) if "finger" in m.joint(i).name]
    print("  joint ranges mm",[(m.joint(i).name,(m.jnt_range[i]*1e3).round(2).tolist()) for i in J[:2]])
    fi=[i for i,q in enumerate(Q) if "finger" in q]
    def gap(j,h,k):
        n=[f"gripper{h}_right_{s}_{k}_g0" for s in "lr"]
        if any(x not in G for x in n): return float("nan")
        a,b=[G.index(x) for x in n]; return 1e3*(np.linalg.norm(L.geom_xpos[j,a]-L.geom_xpos[j,b])-2*m.geom(n[0]).size[1])
    for t in (0,.5,2,3,r["t_close_s"]-.05,r["t_lift_s"]-.05,24.9):
        j=int(np.argmin(abs(L.time-t)))
        print(f"  t={L.time[j]:5.2f} joints mm",(L.qpos[j,fi]*1e3).round(2),*[f"hand{h}: pad gap {gap(j,h,'fingerpad'):.1f} tip gap {gap(j,h,'fingertip'):.1f}" for h in (0,1)])
