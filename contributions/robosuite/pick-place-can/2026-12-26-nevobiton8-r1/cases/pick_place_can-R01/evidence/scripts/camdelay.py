"""camdelay.py PYDEPS DATASETDIR: start delay of the real hand seen by the wrist camera, independent of the logged width.
1. camera lag: shift that best aligns the frame-to-frame image change with the arm's joint speed (arm encoders).
2. for gripper commands given while the arm is still: first step at which the image change leaves its own rest level (mean + 6 sd, and 2 grey levels... see thr),
   against the start of motion extrapolated from the logged width (as in delay.py)."""
import sys;sys.path.insert(0,sys.argv[1])
import numpy as np,pyarrow.parquet as pq
d=sys.argv[2];V=np.memmap(d+"/wrist.gray",np.uint8,"r").reshape(-1,128,128);t=pq.read_table(d+"/d.parquet",columns=["action","observation.state","episode_index"])
A=np.stack(t["action"].to_numpy()).astype(float);S=np.stack(t["observation.state"].to_numpy()).astype(float);E=t["episode_index"].to_numpy();N=len(V)
D=np.zeros(N)
for a in range(1,N,2000):
    b=min(a+2000,N);D[a:b]=np.abs(V[a:b].astype(np.int16)-V[a-1:b-1]).mean((1,2))          # change over the step ending at frame i
q=np.zeros(N);q[1:]=np.linalg.norm(np.diff(S[:N,:7],axis=0),axis=1);new=np.r_[True,E[1:N]!=E[:N-1]];D[new]=0;q[new]=0
x=np.log(q+1e-4);y=np.log(D+.3);x-=x.mean();y-=y.mean();L=np.arange(-4,7);c=np.array([np.corrcoef(x[10:N-10],y[10+l:N-10+l])[0,1] for l in L]);m=int(c.argmax());p=0 if m in(0,len(L)-1) else .5*(c[m-1]-c[m+1])/(c[m-1]-2*c[m]+c[m+1])
lag=L[m]+p;print("correlation by shift",dict(zip(L.tolist(),c.round(3).tolist())));print(f"camera lags the arm encoders by {lag:.2f} steps")
g=A[:N,-1]>0;out={True:[],False:[]};v=4.61
for i in np.nonzero(np.diff(g.astype(int)))[0]+1:
    if i<8 or i+22>N or E[i-6]!=E[i+21] or np.any(g[i:i+15]!=g[i]) or np.any(g[i-6:i]!=g[i-1]):continue
    w=S[i-1:i+21,7]*1000
    if abs(w[-1]-w[0])<15:continue
    k=np.nonzero(np.abs(np.diff(w))>.05)[0]+1;tr=[(j-1)-abs(w[j]-w[0])/v for j in k if 3<abs(w[j]-w[0])<abs(w[-1]-w[0])-3]
    if not tr:continue
    r=D[i-5:i+2];thr=r.mean()+max(6*r.std(),.25);h=np.nonzero(D[i+1:i+20]>thr)[0]
    if not len(h):continue
    o=h[0]+1
    if q[i-5:i+o+1].max()>float(sys.argv[3]):continue   # the arm must be still until then (rad per step)
    out[bool(g[i])].append((o-.5-lag,np.mean(tr)-.5))
for b,nm in((True,"close"),(False,"open")):
    z=np.array(out[b])
    if len(z):print(nm,"n",len(z),"camera onset (lag removed), s: pct 25/50/75",(np.percentile(z[:,0],[25,50,75])*.05).round(3),"| width log start, s",(np.percentile(z[:,1],[25,50,75])*.05).round(3),"| median difference log - camera, s",round(np.median(z[:,1]-z[:,0])*.05,3),"| min camera",round(z[:,0].min()*.05,3))
