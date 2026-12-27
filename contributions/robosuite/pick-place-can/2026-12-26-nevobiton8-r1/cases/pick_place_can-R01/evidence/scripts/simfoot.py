"""simfoot.py LOGDIR...: the simulated hand's start delay and travel speed after the close and open commands of run.json (line through 20 % and 80 % of the travel, extrapolated back)."""
import sys;sys.path.insert(0,"sim/tools/lib")
import rlr_log,numpy as np,json
for d in sys.argv[1:]:
    L=rlr_log.Log(d);q=L.names["qpos"];w=(L.qpos[:,q.index("gripper0_right_finger_joint1")]-L.qpos[:,q.index("gripper0_right_finger_joint2")])*1e3;r=json.load(open(d+"/run.json"))["scene_metrics"]
    for nm,t0,T in(("close",r["t_close_s"],1.2),("open",r["t_release_s"],1.2)):
        i=np.nonzero((L.time>=t0)&(L.time<t0+T))[0];x=abs(w[i]-w[i[0]]);X=x[-1];a,b=[int(np.argmax(x>f*X)) for f in(.2,.8)];v=(x[b]-x[a])/(L.time[i[b]]-L.time[i[a]])
        print(f"{d.split('/')[-1]} {nm} at {t0:.2f} s: width {w[i[0]]:.1f} -> {w[i[-1]]:.1f} mm, travel {v:.0f} mm/s, start of motion {L.time[i[a]]-t0-x[a]/v:.3f} s, 95% of travel after {L.time[i[int(np.argmax(x>.95*X))]]-t0:.3f} s")
