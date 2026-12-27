"""lift.py DEMODIR REALDIR: time from the close command to the hand 5 mm above its lowest point, simulated robomimic Can demos 0-199 against real ones (same task, same lab)."""
import sys,glob,numpy as np
def T(h,c):
    m=h[c:c+30].argmin()+c;return np.argmax(h[m:]>h[m]+.005)+m-c
s=[];
for i in range(200):
    z=np.load(f"{sys.argv[1]}/demo_{i:03d}.npz");c=int(np.argmax(z["action"][:,6]>0));s.append(T(z["hand_pos"][:,2],c))
r=[T(z["ee"][:,2],int(z["sw"][0])) for z in (np.load(f) for f in sorted(glob.glob(sys.argv[2]+"/*.npz")))]
for n,v in(("simulated",s),("real",r)):print(n,"n",len(v),"hand 5 mm up after the close command, control steps: min/median/max",min(v),np.median(v),max(v),"=",round(np.median(v)*.05,3),"s at 20 Hz")
print("demos 20-39:",dict(zip(range(20,40),[int(x) for x in s[20:40]])))
