"""Controller-free test of Sawyer's base joint: constant torque TAU on joint 0, every other arm joint held, no gravity.
python3 torque.py OUT.csv ENV[:configuration] [TAU] [CHANGE]   (CHANGE: gap1um, mu0, pyramidal, step0.5ms, tight, one at a time; PYTHONPATH = an export)"""
import sys, numpy as np, mujoco, robosuite as suite
out,envn=sys.argv[1:3]; tau=float(sys.argv[3]) if len(sys.argv)>3 else 80.0
name,_,cfg=envn.partition(":"); two=name.startswith("TwoArm")
e=suite.make(name,robots=["Sawyer"]*2 if two else "Sawyer",**({"env_configuration":cfg} if cfg else {}),has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,seed=0)
e.reset(); m=e.sim.model._model; d=e.sim.data._data
ch=sys.argv[4] if len(sys.argv)>4 else ""
for r in range(2 if two else 1):
    A,B=m.geom(f"robot{r}_link0_collision").id,m.geom(f"robot{r}_base_col").id
    if ch=="gap1um": m.geom_size[A,0]-=1e-6                      # 1 micrometre of clearance
    if ch=="mu0": m.geom_friction[A,:]=m.geom_friction[B,:]=1e-5  # smallest friction MuJoCo accepts
if ch=="pyramidal": m.opt.cone=0
if ch=="step0.5ms": m.opt.timestep=5e-4
if ch=="tight": m.opt.tolerance=1e-15; m.opt.iterations=1000
rows=[]
for r in range(2 if two else 1):
    d0=mujoco.MjData(m); d0.qpos[:]=d.qpos; mujoco.mj_forward(m,d0)
    j=m.joint(f"robot{r}_right_j0"); a=int(j.dofadr[0]); qa=int(j.qposadr[0])
    mujoco.mj_mulM(m,d0,(v:=np.zeros(m.nv)),np.eye(m.nv)[a]); I=v[a]
    keep=m.dof_damping.copy(),m.opt.gravity.copy()
    m.opt.gravity[:]=0; m.dof_damping[:]=1e5; m.dof_damping[a]=keep[0][a]
    g={m.geom(f"robot{r}_link0_collision").id,m.geom(f"robot{r}_base_col").id}
    d0.qvel[:]=0; d0.ctrl[:]=0; d0.qpos[qa]=-3.0; n=t=0; T=[]
    while t*m.opt.timestep<8 and d0.qpos[qa]<3.0:
        d0.qfrc_applied[:]=0; d0.qfrc_applied[a]=tau; mujoco.mj_step(m,d0); t+=1
        hit=any({int(c.geom1),int(c.geom2)}==g for c in d0.contact[:d0.ncon]); n+=hit
        T.append((d0.time,d0.qpos[qa],d0.qvel[a],int(hit))); 
    T=np.array(T); s=T[len(T)//2:]
    rows.append((envn,r,I,t*m.opt.timestep,n/t,T[:,2].max(),s[:,2].mean()))
    np.savetxt(out.replace(".csv",f"_{r}.traj.csv"),T,delimiter=",",header="time_s,q0_rad,w0_rad_s,touch",fmt="%.6g")
    m.dof_damping[:],m.opt.gravity[:]=keep
with open(out,"w") as f:
    f.write("env,robot,joint_inertia_kgm2,time_to_cross_6rad_s,touch_fraction,max_speed_rad_s,mean_speed_2nd_half_rad_s\n")
    for q in rows: f.write(",".join(x if isinstance(x,str) else f"{x:.4g}" for x in q)+"\n")
print(open(out).read())
