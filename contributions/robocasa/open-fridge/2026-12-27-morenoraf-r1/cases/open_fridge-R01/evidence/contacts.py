"""contacts.py OUT.json RUN_B_ASIS RUN_B_FIX RUN_A_FIX: from the 2 ms logs.
Scene B (both runs): every interval after 7.0 s in which the robot touches the opened door (gaps under 150 ms joined), its impulse about the hinge (positive opens),
largest 10 ms mean torque, angle and speed at both ends; when the door passes 1.414 rad; when a free door released at 7.65 s would.
Scene A (corrected): single-sample pull at the handle before 3.10 s, the 10 ms and 50 ms means, the longest time above 25 N, the largest door angle and speed."""
import sys, json, numpy as np; sys.path.insert(0,"sim/tools/lib"); import rlr_log, mujoco
def load(run):
    L=rlr_log.Log(run); m=L.model(); door=L.meta["fridge_doors"][0]; J=m.joint(door+"_joint"); a=J.dofadr[0]; b=J.bodyid[0]
    q=np.asarray(L.qpos[:,J.qposadr[0]]); v=np.asarray(L.qvel[:,a]); t=np.asarray(L.time)-L.time[0]
    d=mujoco.MjData(m); d.qpos[:]=L.qpos[0]; mujoco.mj_forward(m,d); hinge=d.xanchor[J.id].copy(); ax=d.xaxis[J.id].copy()
    sub={k for k in range(m.nbody) if k==b or m.body_parentid[k]==b}; G=m.geom_bodyid
    rh=max(np.hypot(*(d.geom_xpos[g]-hinge)[:2]) for g in range(m.ngeom) if G[g] in sub and "handle" in m.geom(g).name and m.geom_group[g]==0)
    M=np.zeros((m.nv,m.nv)); mujoco.mj_fullM(m,M,d.qM)
    rob=[m.body(k).name.startswith(("robot0","gripper0")) for k in range(m.nbody)]
    F=np.asarray(L.contact_force_world()); P=np.asarray(L.a["contact_pos"]) if "contact_pos" in L.a else np.asarray(L.contact_pos)
    tau=np.zeros(len(t)); n=np.zeros(len(t),int)
    for k in range(len(t)-1):
        i=L.contact_slice(k)
        for f,p,g1,g2 in zip(F[i],P[i],L.contact_geom1[i],L.contact_geom2[i]):
            b1,b2=G[g1],G[g2]; s=1 if rob[b1] and b2 in sub else -1 if rob[b2] and b1 in sub else 0
            if s: tau[k]+=s*float(np.dot(np.cross(p-hinge,f),ax)); n[k]+=1
    return t,q,v,tau,n,float(rh),float(M[a,a])
R=lambda x,k=4: round(float(x),k)
mean=lambda x,k: np.convolve(x,np.ones(k)/k,"valid")
def scene_b(run):
    t,q,v,tau,n,rh,I=load(run); h=t[1]-t[0]; on=[k for k in range(len(t)) if n[k] and t[k]>=7.0]; iv=[]
    for k in on:
        if iv and k-iv[-1][1]<=round(.15/h): iv[-1][1]=k
        else: iv.append([k,k])
    out=dict(I=R(I,2),contacts=[dict(t=[R(t[a],3),R(t[b],3)],q=[R(q[a]),R(q[b])],v=[R(v[a]),R(v[b])],impulse_Nms=R(tau[a:b+1].sum()*h,3),
        peak_abs_torque_10ms_mean_Nm=R(np.abs(mean(tau[a:b+1],5)).max() if b-a>=4 else np.abs(tau[a:b+1]).max(),1)) for a,b in iv])
    g=np.nonzero(q>=1.414)[0]; out["passes_1.414"]=dict(t=R(t[g[0]],3),v=R(v[g[0]]),touched=bool(n[g[0]])) if len(g) else None
    k=int(np.argmin(abs(t-7.65))); x,w,s=float(q[k]),float(v[k]),float(t[k])
    while w>0 and x<1.414: w-=5e-4*(1+w+.05*x)/I; x+=5e-4*w; s+=5e-4
    out["free_door_from_7.65"]=dict(passes_1_414=bool(x>=1.414),t=R(s,3),v=R(w),q=R(x)); out["max_q"]=R(q.max()); return out
def scene_a(run):
    t,q,v,tau,n,rh,I=load(run); h=t[1]-t[0]; F=tau/rh; w=t<3.10; f=F[w]; best=c=0
    for x in f: c=c+1 if x>25 else 0; best=max(best,c)
    k=int(f.argmax()); return dict(I=R(I,3),r_h=R(rh,3),largest_single_sample_N=R(f.max(),1),at_t=R(t[k],3),samples_above_25N=int((f>25).sum()),of_samples_in_contact=int((n[w]>0).sum()),longest_time_above_25N_ms=R(best*h*1e3,1),
        largest_10ms_mean_N=R(mean(f,5).max(),1),largest_50ms_mean_N=R(mean(f,25).max(),1),largest_door_angle_rad=R(q[w].max(),5),largest_door_speed_rad_s=R(v[w].max(),4))
o=dict(B_as_is=scene_b(sys.argv[2]),B_corrected=scene_b(sys.argv[3]),A_corrected=scene_a(sys.argv[4])); json.dump(o,open(sys.argv[1],"w"),indent=1); print(json.dumps(o,indent=1))
