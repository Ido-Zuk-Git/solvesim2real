"""Every finger-free interval (>=0.2 s) of a nut on its bolt: drop h_end-h_start beyond turning, and the hardest downward finger push in the 0.3 s before it.  A drop is 'unpushed' if that push < 50 N.  release.py RUN..."""
import json,sys,numpy as np
for d in sys.argv[1:]:
    D=json.load(open(d+"/log/description.json"));Z=np.load(d+"/log/state.npz");t=Z["time"];n=[0,0,0,0];out=[]
    for i in range(3):
        P=Z[f"nut{i}_pose"];b=np.array(D["bolts_xy_top_m"][f"bolt{i}"]);q=P[:,3:];F=Z["nut_contact"][:,i];z=8.6-1000*(P[:,2]-b[2]);r=1000*np.hypot(*(P[:,:2]-b[:2]).T)
        yaw=np.degrees(np.unwrap(2*np.arctan2(q[:,2],q[:,3])));f=F[:,2:6,3].sum(1);fz=F[:,2:6,2].sum(1)
        free=(f==0)&(r<5)&(z>.5)&(z<45)&(F[:,1,3]>0);e=np.flatnonzero(np.diff(np.r_[0,free.astype(int),0]));
        for a,c in zip(e[::2],e[1::2]):
            if c-a<50: continue
            s=(z[c-1]-z[a])+(yaw[c-1]-yaw[a])/120;p=-fz[max(0,a-75):a].min() if a else 0;pushed=p>=50;n[2*pushed]+=1
            if s>=1: n[2*pushed+1]+=1;out.append(f"   nut{i} t={t[a]:.2f}-{t[c-1]:.2f} h {z[a]:.2f}->{z[c-1]:.2f} slip {s:.2f}, push before {p:.0f} N")
    print(f"{d.split('/')[-1]}: unpushed releases {n[0]}, of which slipped >=1 mm {n[1]}; after a push >=50 N: {n[2]}, slipped {n[3]}");print("\n".join(out)) if out else None
