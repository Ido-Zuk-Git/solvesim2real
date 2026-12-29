"""When the goal moves and when the plug strikes, seed 2 (arm that inserts); per 0.04 s command from 5.7 s."""
import numpy as np, json
from scipy.spatial.transform import Rotation as R
C="pjl/cases/plugin-R01/runs/"; O=np.array([.00703,.0064,0])
arm=json.load(open("pjl/cases/plugin-R01/evidence/page_data.json"))["as_is"]["arm"]; print(arm)
for r in("as_is","corrected"):
    z=np.load(C+r+"/log/state.npz"); t=(np.arange(len(z["phase"]))+1)*.004
    v=R.from_quat(z["socket"][:,[4,5,6,3]]).inv().apply(z["charger"][:,:3]-z["socket"][:,:3])-O
    g=z[arm+"_qtarget"][9::10,:6]; q=z[arm+"_qpos"][9::10,:6]; T=t[9::10]; print(r,"| t phase | largest goal step (rad) | error joints 1-6 (mrad) | x y (mm) h (mm)")
    for k in np.flatnonzero((T>5.7)&(T<6.45)):
        i=10*k+9; print(f"{T[k]:.2f} {z['phase'][i]:9s} {np.abs(g[k]-g[k-1]).max():.4f}", np.round((g[k]-q[k])*1e3).astype(int), np.round(v[i,:2]*1e3,1), round(v[i,2]*1e3-20.2,1))
