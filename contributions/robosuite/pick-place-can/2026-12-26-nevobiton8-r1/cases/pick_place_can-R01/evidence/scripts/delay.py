"""delay.py PYDEPS NAME=PARQUET ...: start delay of the real Franka Hand from logs of command and measured width (20 Hz).
Only first appearances of a new width value are used (the logged width is refreshed about 6 times a second). A line of the
dataset's own travel speed through the travel points is extrapolated back to the resting width: its foot is the start of motion.
Control: lag of the arm behind its own commands (peak of the cross-correlation of commanded and measured speed)."""
import sys;sys.path.insert(0,sys.argv[1])
import pyarrow.parquet as pq,numpy as np
P=lambda v:np.percentile(v,[5,25,50,75,95]).round(2)
for a_ in sys.argv[2:]:
    name,f=a_.split("=");t=pq.read_table(f,columns=["action","observation.state","episode_index"])
    A=np.stack(t["action"].to_numpy()).astype(float);S=np.stack(t["observation.state"].to_numpy()).astype(float);E=t["episode_index"].to_numpy()
    g=A[:,-1]>np.median(np.unique(A[:,-1].round(2)));w=S[:,7]*1000;ev=[];sl=[];lag=[];C=np.zeros(21)
    for e in np.unique(E):
        i=np.nonzero(E==e)[0];a=g[i];x=w[i];s=np.nonzero(np.diff(a.astype(int)))[0]+1
        ca=np.linalg.norm(A[i][:,:3],axis=1);q=S[i][:,:7]
        if len(i)>60:
            v=np.linalg.norm(np.diff(q,axis=0),axis=1);ca=ca[:-1];ca=ca-ca.mean();v=v-v.mean()
            C+=[(ca[:len(ca)-L]*v[L:]).sum() for L in range(21)]
        for n,c in enumerate(s):
            hi=min(s[n+1] if n+1<len(s) else len(i),c+45)
            if c<4 or hi-c<20 or np.ptp(x[c-4:c+1])>.5:continue
            y=x[c-1:hi];k=np.nonzero(np.abs(np.diff(y))>.05)[0]+1          # first appearances; index = steps after the command step + 1
            if not len(k):continue
            w0=y[0];wf=y[-1]
            if abs(wf-w0)<20:continue
            tr=[(j-1,abs(y[j]-w0)) for j in k if 3<abs(y[j]-w0)<abs(wf-w0)-3]  # steps after the command, mm travelled
            ev.append((wf<w0,tr))
            if len(tr)>1:sl+=[(tr[m+1][1]-tr[m][1])/(tr[m+1][0]-tr[m][0]) for m in range(len(tr)-1)]
    v=np.median(sl);clock=v/100.0                                            # s per step if the hand travels at its 100 mm/s maximum
    print(f"== {name}: travel {v:.2f} mm/step = {v*20:.0f} mm/s at the nominal 20 Hz; if the hand moves at its maximum 100 mm/s a step lasts {v:.0f}0 ms/10 = {v*10:.0f} ms; arm lag {int(np.argmax(C))} steps")
    for nm,cl in(("close",True),("open",False)):
        d=np.array([np.mean([t-m/v for t,m in tr]) for c,tr in ev if c==cl and tr])
        print(f"   {nm}: n {len(d)}; start of motion after the command, steps pct 5/25/50/75/95 {P(d)}; s at 20 Hz: {P(d*.05)}; share under 0.2 s {np.mean(d*.05<.2):.3f}, under 0.25 s {np.mean(d*.05<.25):.3f}")
