"""Sideways distance (across the bar) between the middle of the finger pads and the bar, when the hands arrive at the bar, per seed.
python3 miss.py OUT.md LOGDIR SEEDS   (LOGDIR/a<seed>: as is, LOGDIR/c<seed>: corrected)"""
import sys, json; sys.path.insert(0,"sim/tools/lib")
from concurrent.futures import ProcessPoolExecutor as P
import numpy as np, rlr_log as RL
O,D,sd=sys.argv[1:4]; a,b=map(int,sd.split("-"))
def one(x):
    k,s=x; p=f"{D}/{k}{s}"; L=RL.Log(p); m=L.model(); G=L.names["key_geoms"]; ph=[L.meta["phase_names"][i] for i in L.phase]; out=[]
    tc=next((float(L.time[i]) for i,q in enumerate(ph) if q=="close"),np.nan)
    for r in (0,1):
        h=G.index(f"pot_handle{r}_c"); f=[[G.index(f"gripper{r}_right_{s}_{g}_g0") for g in("fingertip","fingerpad")] for s in"lr"]
        c=L.geom_xmat[:,h].reshape(-1,3,3)[:,:,1]; bar=L.geom_xpos[:,h]
        l,rr=[np.mean([L.geom_xpos[:,g] for g in q],0) for q in f]
        off=np.abs(((l+rr)/2-bar)[:,:]*c).sum(1)*0+np.abs((((l+rr)/2-bar)*c).sum(1))*1e3; tip=1e3*np.min([L.geom_xpos[:,q[0],2] for q in f],0)-bar[:,2]*1e3
        gap=1e3*np.abs(((l-rr)*c).sum(1))
        i=next((i for i in range(len(tip)) if L.phase[i]==1 and tip[i]<28),None)   # the tip centre is one bar height above its top
        j0=int(m.joint(f"robot{r}_right_j0").qposadr[0]); v=int(m.joint(f"robot{r}_right_j0").dofadr[0]); n=int(2.4/m.opt.timestep)
        vm=np.abs(L.qvel[:n,v]).max(); q1=L.qpos[int(1/m.opt.timestep),j0]-L.qpos[0,j0]
        out.append((off[i] if i else np.nan,float(L.time[i]) if i else np.nan,off[int(1.5/m.opt.timestep)],q1,vm))
    return x,json.load(open(p+"/run.json"))["scene_metrics"],tc,out
if __name__=="__main__":
    with P(6) as e: R=list(e.map(one,[(k,s) for s in range(a,b+1) for k in "ac"]))
    with open(O,"w") as f:
        w=lambda s:(print(s),f.write(s+"\n"))
        w("| seed | version | success | fingers close at, s | miss at the bar, robot 0, mm (time, s) | robot 1 | joint 0 turned in the first 1.0 s, rad: robot 0, 1 | pot height at the end, mm |\n|---|---|---|---|---|---|---|---|")
        for (k,s),M,tc,o in R: w(f"| {s} | {'as is' if k=='a' else 'corrected'} | {M['success']} | {tc:.2f} | {o[0][0]:.1f} ({o[0][1]:.2f}) | {o[1][0]:.1f} ({o[1][1]:.2f}) | {o[0][3]:.3f}, {o[1][3]:.3f} | {M['pot_elevation_mm']:.0f} |")
