"""hold.py LOGDIR...: runs that hold the can: start of opening (method of simfoot.py is applied separately) and how far the pair of fingers floats sideways.
sideways offset = (q1 - q2)/2, q1 and q2 the travel of finger 1 and finger 2 from the closed middle; window: 0.8 s after the close command to the release."""
import sys,json;sys.path.insert(0,"sim/tools/lib")
import rlr_log,numpy as np
for d in sys.argv[1:]:
    L=rlr_log.Log(d);q=L.names["qpos"];r=json.load(open(d+"/run.json"))["scene_metrics"];t=L.time
    a,b=[L.qpos[:,q.index(f"gripper0_right_finger_joint{k}")]*1e3*s for k,s in((1,1),(2,-1))]
    i=(t>=r["t_close_s"]+.8)&(t<r["t_release_s"]);x=((a-b)/2)[i]
    print(f"{d.split('/')[-1]}: success {r['success']}, width while holding {np.median((a+b)[i]):.1f} mm, sideways offset: largest {abs(x).max():.2f} mm, range {x.min():.2f} to {x.max():.2f} mm")
