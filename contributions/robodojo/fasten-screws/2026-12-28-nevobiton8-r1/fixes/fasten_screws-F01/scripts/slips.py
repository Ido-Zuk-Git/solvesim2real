"""slips.py RUN...   each slip of >= 2 mm in 0.2 s: when, how far, depth, tilt, forces; and each nut's total descent beyond turning since it first sat on the bolt"""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D=json.load(open(d+"/log/description.json")); Z=np.load(d+"/log/state.npz"); t=Z["time"]; print(d.split("/")[-1])
    for i in range(3):
        P=Z[f"nut{i}_pose"]; b=np.array(D["bolts_xy_top_m"][f"bolt{i}"]); q=P[:,3:]; z=8.6-1000*(P[:,2]-b[2]); yaw=np.degrees(np.unwrap(np.arctan2(2*(q[:,0]*q[:,1]+q[:,2]*q[:,3]),1-2*(q[:,1]**2+q[:,2]**2)))); rr=1000*np.hypot(*(P[:,:2]-b[:2]).T); e=z+yaw/120
        F=Z["nut_contact"][:,i]; dn=-F[:,2:6,2].sum(1); tilt=np.degrees(np.arccos(np.clip(1-2*(q[:,0]**2+q[:,1]**2),-1,1)))
        on=(rr<4)&(z>1.5)&(z<45); s=np.where(on[50:]&on[:-50],e[50:]-e[:-50],0); k=0
        if not on.any(): print(" nut",i,"never on"); continue
        idx=np.flatnonzero(on); print(f" nut {i} first on {t[idx[0]]:.2f} s, last on {t[idx[-1]]:.2f}, end depth {z[-1]:.1f}, off {rr[-1]:.1f}; from first to last on: down {z[idx[-1]]-z[idx[0]]:.1f} mm, turned {yaw[idx[0]]-yaw[idx[-1]]:.0f} deg")
        while k<len(s):
            if s[k]>=2:
                m=k+int(np.argmax(s[k:k+50])); w=slice(m,m+50); print("   slip t=%.2f %.1f mm, depth %.1f, tilt at start %.1f max %.1f, push max %.0f N, finger sum max %.0f, bolt max %.0f"%(t[m],s[m],z[m],tilt[m],tilt[w].max(),dn[w].max(),F[w,2:6,3].sum(1).max(),F[w,1,3].max())); k=m+50
            else: k+=1
