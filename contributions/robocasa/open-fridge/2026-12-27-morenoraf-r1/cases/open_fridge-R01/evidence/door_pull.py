"""door_pull.py OUT.csv RUNDIR: every 0.01 s from the log: door angle q, speed v, torque of the robot's contacts on the door about the hinge (positive opens), that torque as a force at the handle radius, and the seal's torque.
Also prints the peak pull, the last robot contact and the torque balance I dv/dt = tau_robot + tau_seal - (friction, damping, spring) check."""
import sys, csv, numpy as np; sys.path.insert(0,"sim/tools/lib"); import rlr_log, mujoco
out,run=sys.argv[1:3]; L=rlr_log.Log(run); m=L.model(); door=L.meta["fridge_doors"][0]
J=m.joint(door+"_joint"); a=J.dofadr[0]; b=J.bodyid[0]; q=np.asarray(L.qpos[:,J.qposadr[0]]); v=np.asarray(L.qvel[:,a]); t=np.asarray(L.time)-L.time[0]
d=mujoco.MjData(m); d.qpos[:]=L.qpos[0]; mujoco.mj_forward(m,d); hinge=d.xanchor[J.id].copy(); ax=d.xaxis[J.id].copy()
sub={k for k in range(m.nbody) if k==b or m.body_parentid[k]==b}
G=m.geom_bodyid; hx=[g for g in range(m.ngeom) if G[g] in sub and "handle" in m.geom(g).name and m.geom_group[g]==0]; rh=max(np.hypot(*(d.geom_xpos[g]-hinge)[:2]) for g in hx)
M=np.zeros((m.nv,m.nv)); mujoco.mj_fullM(m,M,d.qM); I=M[a,a]
rob=np.array([m.body(k).name.startswith(("robot0","gripper0")) for k in range(m.nbody)])
F=np.asarray(L.contact_force_world()); P=np.asarray(L.a["contact_pos"]) if "contact_pos" in L.a else np.asarray(L.contact_pos)
seal=[i for i in range(m.nu) if m.actuator(i).name==door+"_joint_seal"]
rows=[]
for k in range(0,len(t)-1,1):
    i=L.contact_slice(k); tau=0; n=0
    for f,p,g1,g2 in zip(F[i],P[i],L.contact_geom1[i],L.contact_geom2[i]):
        b1,b2=G[g1],G[g2]
        if rob[b1] and b2 in sub: s=1
        elif rob[b2] and b1 in sub: s=-1
        else: continue
        tau+=s*float(np.dot(np.cross(p-hinge,f),ax)); n+=1
    ts=float(np.clip(m.actuator_biasprm[seal[0],0]+m.actuator_biasprm[seal[0],1]*q[k],*m.actuator_forcerange[seal[0]])) if seal else 0.
    rows.append((t[k],q[k],v[k],tau,tau/rh,ts,n))
R=np.array(rows); w=csv.writer(open(out,"w")); w.writerow("t_s q_rad v_rad_s tau_robot_Nm pull_at_handle_N tau_seal_Nm n_contacts".split())
K=25
for k in range(0,len(R),5):
    s=R[k:k+5]; w.writerow([round(float(x),4) for x in (s[0,0],s[0,1],s[0,2],s[:,3].mean(),s[:,4].mean(),s[0,5],s[:,6].max())])
sm=np.convolve(R[:,4],np.ones(K)/K,"same"); c=R[R[:,6]>0]
print(run,"I %.2f r_h %.3f; max q %.4f; peak pull (50 ms mean) %.1f N at t=%.2f; last robot contact t=%.2f q=%.3f; last contact before q=1.3: t=%.2f"%(I,rh,q.max(),sm.max(),R[sm.argmax(),0],c[-1,0],c[-1,1],c[c[:,1]<1.3][-1,0]))
if "--window" in sys.argv:
    x,y=map(float,sys.argv[sys.argv.index("--window")+1:][:2])
    for k in range(0,len(R),25):
        if x<=R[k,0]<=y: print("t %.2f q %.4f v %.3f pull %.1f N seal %.1f Nm n %d"%(R[k,0],R[k,1],R[k,2],sm[k],R[k,5],R[k,6]))
