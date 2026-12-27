"""clock.py DIR: step duration of the real log = finite-difference displacement / logged ee velocity needs ee_vel; here: fetch ee_vel for 5 demos."""
import sys;sys.path.insert(0,sys.argv[1])
import rh,h5py,numpy as np
d=h5py.File(rh.H(sys.argv[2]),"r")["data"]
for i in range(3):
    e=d[f"demo_{i}"];p=e["obs/ee_pose"][:,:3];v=e["obs/ee_vel"][:,:3];dp=p[1:]-p[:-1];vm=(v[1:]+v[:-1])/2
    print(i,"step duration s (least squares xyz)",[(round(float((dp[:,k]*vm[:,k]).sum()/(vm[:,k]**2).sum()),4)) for k in range(3)])
