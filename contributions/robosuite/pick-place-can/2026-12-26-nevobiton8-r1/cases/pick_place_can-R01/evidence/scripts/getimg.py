"""getimg.py LIBDIR URL OUTDIR DEMO...: per demo actions, finger width, ee pose and wrist images in windows [-3,+20) steps round every gripper switch."""
import sys,time,os;sys.path.insert(0,sys.argv[1])
import rh,h5py,numpy as np
h=rh.H(sys.argv[2]);d=h5py.File(h,"r")["data"]
for i in sys.argv[4:]:
    out=f"{sys.argv[3]}/real_{int(i):03d}.npz"
    if os.path.exists(out):continue
    t=time.time();e=d[f"demo_{i}"];a=e["actions"][:];g=e["obs/gripper_position"][:,0];ee=e["obs/ee_pose"][:]
    sw=np.nonzero(np.diff(np.sign(a[:,6])))[0]+1;o=dict(a=a,g=g,ee=ee,sw=sw)
    for j,c in enumerate(sw[:4]):
        lo=max(0,c-3);hi=min(len(a),c+20);o[f"w{j}"]=e["obs/image_wrist"][lo:hi];o[f"lo{j}"]=lo
    np.savez_compressed(out,**o);print(i,sw,round(h.got/1e6,1),"MB",h.req,"req",round(time.time()-t,1),"s",flush=True)
