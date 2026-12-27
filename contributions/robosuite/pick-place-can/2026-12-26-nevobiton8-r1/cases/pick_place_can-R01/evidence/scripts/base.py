"""base.py PYDEPS NAME=PARQUET ...: closing delay = fixed part b + waiting for the open command still being executed, uniform in [0,T] (Deoxys re-sends move(open) at every step and each call blocks).
Fit of b, T and gaussian timing noise s to the measured start delays (maximum likelihood on a grid); opening after a grasp has no such wait."""
import sys;sys.path.insert(0,sys.argv[1])
import pyarrow.parquet as pq,numpy as np,math
erf=np.vectorize(math.erf)
for a_ in sys.argv[2:]:
    name,f=a_.split("=");t=pq.read_table(f,columns=["action","observation.state","episode_index"])
    A=np.stack(t["action"].to_numpy()).astype(float);w=np.stack(t["observation.state"].to_numpy()).astype(float)[:,7]*1000;E=t["episode_index"].to_numpy()
    g=A[:,-1]>np.median(np.unique(A[:,-1].round(2)));D={0:[],1:[]};v=4.61
    for e in np.unique(E):
        i=np.nonzero(E==e)[0];x=w[i];s=np.nonzero(np.diff(g[i].astype(int)))[0]+1
        for n,c in enumerate(s):
            hi=min(s[n+1] if n+1<len(s) else len(i),c+45)
            if c<15 or hi-c<20 or np.ptp(x[c-4:c+1])>.5 or (n and c-s[n-1]<30):continue
            y=x[c-1:hi];k=np.nonzero(np.abs(np.diff(y))>.05)[0]+1;w0=y[0];wf=y[-1]
            if abs(wf-w0)<20:continue
            tr=[(j-1)-abs(y[j]-w0)/v for j in k if 3<abs(y[j]-w0)<abs(wf-w0)-3]
            if tr:D[int(wf<w0)].append(np.mean(tr)*.05)
    x=np.array(D[1]);x=x[(x>0)&(x<1)];best=(-1e99,)
    for b in np.arange(.05,.45,.01):
        for T in np.arange(.05,.7,.02):
            for s in(.02,.03,.04,.06):
                p=(erf((x-b)/s/2**.5)-erf((x-b-T)/s/2**.5))/(2*T);L=np.log(.98*p+.02).sum()
                if L>best[0]:best=(L,b,T,s)
    print(f"{name}: closing n {len(x)}: fixed part {best[1]:.2f} s, wait 0..{best[2]:.2f} s, noise {best[3]:.2f} s; histogram 0.05 s bins from 0:",np.histogram(x,np.arange(0,.85,.05))[0],f"| opening n {len(D[0])} median {np.median(D[0]):.3f} s")
