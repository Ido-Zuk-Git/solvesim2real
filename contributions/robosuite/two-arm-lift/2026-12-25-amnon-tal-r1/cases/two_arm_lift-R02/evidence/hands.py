"""How each run of seeds 0-9 ends, and what each hand holds: python3 hands.py OUT.md LOGDIR SEEDS   (logs as for miss.py)"""
import sys, json; sys.path.insert(0,"sim/tools/lib")
from concurrent.futures import ProcessPoolExecutor as P
import numpy as np, rlr_log as RL
O,D,sd=sys.argv[1:4]; a,b=map(int,sd.split("-"))
def one(x):
    k,s=x; L=RL.Log(f"{D}/{k}{s}"); n=L.names["geom"]; pot=L.names["key_bodies"].index("pot_root"); T=len(L.time)-1
    z=1e3*(L.body_xpos[:,pot,2]-L.body_xpos[0,pot,2]); q=L.body_xquat[:,pot]; tilt=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1)))
    row=np.repeat(np.arange(len(L.time)),np.diff(L.contact_offset)[:len(L.time)]); F=L.contact_force_world(); g1,g2=L.contact_geom1,L.contact_geom2; out=[]
    ph=[L.meta["phase_names"][i] for i in L.phase]; t0=next((i for i,p in enumerate(ph) if p=="lift"),None); K=L.names["key_geoms"]; KB=L.names["key_bodies"]
    for r in (0,1):
        hand=np.array([g.startswith(f"gripper{r}") for g in n]); left=np.array([g.startswith(f"gripper{r}") and "_l_finger" in g for g in n]); right=np.array([g.startswith(f"gripper{r}") and "_r_finger" in g for g in n])
        isp=np.array([g.startswith("pot_") for g in n]); own=np.array([g.startswith(f"pot_handle{r}") for g in n])
        c=((hand[g1]&isp[g2])|(isp[g1]&hand[g2])); up=np.where(isp[g2],F[:,2],-F[:,2])
        w=c&(row>=T-500)&(row<T)                       # last second
        both=lambda S:len(np.unique(row[w&(S[g1]|S[g2])]))/500
        parts=sorted({(n[i] if hand[i] else n[j]).replace(f"gripper{r}_right_","")+" on "+(n[j] if hand[i] else n[i]) for i,j in zip(g1[w],g2[w])})
        h=K.index(f"pot_handle{r}_c"); f=[K.index(f"gripper{r}_right_{s_}_fingertip_g0") for s_ in "lr"]
        v=np.mean(L.geom_xpos[T-1][f],0)-L.geom_xpos[T-1,h]
        j=[L.names["qpos"].index(nm) for nm in L.names["qpos"] if nm.startswith(f"gripper{r}_right") ]; o=(L.qpos[T-1,j[0]]-L.qpos[T-1,j[1]])*1e3
        out.append((both(left),both(right),up[w].sum()/500,o,1e3*np.linalg.norm(v),1e3*(L.geom_xpos[T-1,h,2]-L.geom_xpos[0,h,2]),parts))
    return x,json.load(open(f"{D}/{k}{s}/run.json"))["scene_metrics"]["success"],z[T-1],tilt[T-1],out
if __name__=="__main__":
    with P(4) as e: R=list(e.map(one,[(k,s) for s in range(a,b+1) for k in "ac"]))
    with open(O,"w") as f:
        w=lambda s:(print(s),f.write(s+"\n"))
        w("Last second of each run; end values at the last step\n\n| seed | version | success | pot height, mm | tilt, deg | hand | left / right finger touches the pot, share of time | mean upward force on the pot, N | opening (joint l - joint r; about 22 open, -23.7 fully closed), mm | finger tips' middle to bar's centre, mm | rise of this bar, mm | touching |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for (k,s),S,z,t,o in R:
            for r,q in enumerate(o): w(f"| {s} | {'as is' if k=='a' else 'corrected'} | {S} | {z:.0f} | {t:.1f} | {r} | {q[0]:.2f} / {q[1]:.2f} | {q[2]:.1f} | {q[3]:.1f} | {q[4]:.0f} | {q[5]:.0f} | {'; '.join(q[6])} |")
