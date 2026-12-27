"""realcan.py DIR: real robomimic Can demos (gripper logs + 20 Hz commands): opening start (steps) by the same back-extrapolation, and the lift time after the close command.
Step duration: 0.066 s (clock.py: displacement / logged velocity), nominal 0.05 s."""
import sys,glob,numpy as np
o=[];l=[]
for f in sorted(glob.glob(sys.argv[1]+"/*.npz")):
    z=np.load(f);g=z["g"]*1000;c,r=z["sw"][0],z["sw"][-1];y=g[r-1:];k=np.nonzero(np.abs(np.diff(y))>.05)[0]+1
    tr=[(j-1)-(y[j]-y[0])/(100*.066) for j in k if y[j]-y[0]>3];h=z["ee"][:,2]
    if tr:o.append(np.mean(tr))
    m=h[c:c+25].argmin()+c;l.append(np.argmax(h[m:]>h[m]+.005)+m-c)
print("opening start, steps:",np.round(o,1),"median",np.median(o),"=",round(np.median(o)*.05,3),"s at 0.05 s/step,",round(np.median(o)*.066,3),"s at 0.066")
print("hand 5 mm up after the close command, steps:",l,"median",np.median(l),"=",np.median(l)*.05,"s /",round(np.median(l)*.066,2),"s")
