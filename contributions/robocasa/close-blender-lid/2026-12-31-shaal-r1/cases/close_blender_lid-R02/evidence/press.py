"""press.py RUN_DIR ...: how hard the controller presses the lid while lowering: vertical force of the lid on the jar (from logged contacts),
and of the hand on the lid; plus the lid's height above home over the lowering."""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL
from scipy.ndimage import median_filter
for p in sys.argv[1:]:
    log=RL.Log(p); m=log.model(); rr=log.meta["run_result"]; L=m.body(rr["lid_body"]).id; j=log.names["key_bodies"].index(rr["lid_body"])
    c1,c2=np.asarray(log.contact_geom1),np.asarray(log.contact_geom2); gb=m.geom_bodyid; b1,b2=gb[c1],gb[c2]
    grip=np.array(["gripper0" in m.body(b).name for b in range(m.nbody)])
    k=np.flatnonzero(((b1==L)&grip[b2])|((b2==L)&grip[b1]))
    F=np.einsum("nij,ni->nj",np.asarray(log.contact_frame)[k].reshape(-1,3,3),np.asarray(log.contact_force)[k][:,:3])
    F=np.where((b2[k]==L)[:,None],F,-F)
    fz=np.zeros(len(log.time)); np.add.at(fz,np.searchsorted(np.asarray(log.contact_offset),k,side="right")-1,F[:,2])
    push=median_filter(-fz,25)                       # downward force of the hand on the lid, 50 ms median
    i=np.asarray(log.phase)==6
    z=log.body_xpos[:,j,2]
    print(f"{p.split('/')[-1]:14s} {rr['blender_model']} success {rr['success']} lid ends {rr['lid_height_above_seat_mm']:.1f} mm over the seat, tilt {rr['lid_tilt_deg']:.1f} deg | lowering {i.sum()*0.002:.1f} s: hand pushes down at most {push[i].max() if i.any() else float('nan'):.0f} N (last 0.2 s: {np.median(push[np.flatnonzero(i)[-100:]]) if i.any() else float('nan'):.0f} N), lid height change in it {1e3*(z[i][0]-z[i][-1]) if i.any() else 0:.0f} mm")
