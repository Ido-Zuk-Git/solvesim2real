"""Everything the page draws, from the two logs: python3 series.py OUT.json AS_IS CORRECTED"""
import sys, json; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL
D={}
for k,p in zip(("as_is","corrected"),sys.argv[2:4]):
    L=RL.Log(p); m=L.model(); G=L.names["geom"]; K=L.names["key_geoms"]; dt=m.opt.timestep; T=len(L.time); row=np.repeat(np.arange(T),np.diff(L.contact_offset)[:T]); o=D[k]={}
    qa=int(m.joint("robot0_right_j0").qposadr[0]); v=int(m.joint("robot0_right_j0").dofadr[0]); s=np.arange(0,1501,10)
    o["t"]=L.time[s].round(4).tolist(); o["q"]=(L.qpos[s,qa]-L.qpos[0,qa]).round(5).tolist(); o["w"]=L.qvel[s,v].round(5).tolist()
    h=K.index("pot_handle0_c"); f=[K.index(f"gripper0_right_{x}_{g}_g0") for x in"lr" for g in("fingertip","fingerpad")]
    c=L.geom_xmat[:,h].reshape(-1,3,3)[:,:,1]; off=1e3*((np.mean(L.geom_xpos[:,f],1)-L.geom_xpos[:,h])*c).sum(1)
    z=np.arange(0,5501,25); o["t2"]=L.time[z].round(3).tolist(); o["miss"]=off[z].round(2).tolist()
    pot=L.names["key_bodies"].index("pot_root"); o["pot"]=(1e3*(L.body_xpos[z,pot,2]-L.body_xpos[0,pot,2])).round(1).tolist()
    o["phases"]=[(L.meta["phase_names"][L.phase[i]],float(L.time[i])) for i in np.flatnonzero(np.diff(L.phase,prepend=-1))]
    a,b=G.index("robot0_link0_collision"),G.index("robot0_base_col"); q=np.isin(L.contact_geom1,(a,b))&np.isin(L.contact_geom2,(a,b)); r=row[q]
    F=L.contact_force[q]; ft=np.hypot(F[:,1],F[:,2]); w=L.qvel[r,v]
    o["n_touch_2.4s"]=int((r<1200).sum()); o["wmax_2.4s"]=float(abs(L.qvel[:1200,v]).max()); o["q_1s"]=float(L.qpos[500,qa]-L.qpos[0,qa]); o["q_1.5s"]=float(L.qpos[750,qa]-L.qpos[0,qa])
    o["motor_1s_mean"]=float(L.qfrc_actuator[:500,v].mean()); o["motor_1s_maxabs"]=float(abs(L.qfrc_actuator[:500,v]).max())
    if len(r):
        i=np.argmax(np.where(r<1200,ft,0)); j=int(r[i]); o["peak"]=dict(t=float(L.time[j]),N=float(F[i,0]),T=float(ft[i]),w0=float(L.qvel[j,v]),w1=float(L.qvel[j+1,v]),motor=float(L.qfrc_actuator[j,v]),constraint=float(L.qfrc_constraint[j,v]),depth=float(L.contact_dist[q][i]),point=(L.contact_pos[q][i]-m.body("robot0_base").pos).tolist(),others=int(((row==j)).sum()))
        x=(r<1200); o["pts"]=[[round(float(a),4),round(float(b),1)] for a,b in zip(abs(w[x]),0.08*ft[x])]; o["touch_t"]=L.time[r[x]].round(3).tolist()
    kk={"radius_sphere":float(m.geom_size[a,0]),"cyl":m.geom_size[b,:2].tolist(),"cyl_z":float(m.geom_pos[b,2]),"sphere_pos":m.geom_pos[a].tolist(),"l0_z":float(m.body_pos[m.geom_bodyid[a],2]),"mu":m.geom_friction[a].tolist(),"base_pos":m.body("robot0_base").pos.tolist(),"weld_parent":int(m.body_weldid[m.geom_bodyid[b]])}; o["geom"]=kk
    hh=[g for g in K if "pot_handle0" in g]; o["bar"]=[m.geom_size[G.index("pot_handle0_c")].tolist()]
    l=1e3*np.abs(((L.geom_xpos[:,f[1]]-L.geom_xpos[:,f[3]])*c).sum(1)); th=[int(np.argmin(m.geom_size[G.index(K[g])])) for g in f]; o["padcentre_gap_2s"]=float(l[1000]); o["pad_size"]=[m.geom_size[G.index(K[g])].tolist() for g in f]
json.dump(D,open(sys.argv[1],"w")); 
for k in D: print(k,{a:b for a,b in D[k].items() if a not in("t","q","w","t2","miss","pot","pts","touch_t")})
