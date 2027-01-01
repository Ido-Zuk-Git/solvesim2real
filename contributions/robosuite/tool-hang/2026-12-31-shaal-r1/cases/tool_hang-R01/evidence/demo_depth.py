"""In the published demonstrations (recorded states, first 60): depth of rod in wall and force-free penetration, and stand slide."""
import sys,h5py,numpy as np,mujoco,robosuite
env=robosuite.make("ToolHang",robots="Panda",has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,seed=0); env.reset()
m=env.sim.model._model; d=mujoco.MjData(m); n=[m.geom(i).name for i in range(m.ngeom)]
w=np.array([x.startswith("stand_wall") for x in n]); fr=np.array([x.startswith("frame_") for x in n]); rg=np.array(["hole1" in x for x in n])
f=h5py.File("sim/demos/robomimic/demo_v15.hdf5"); A=[];B=[]
for i in range(60):
    s=f["data"][f"demo_{i}"]["states"][:]; p=r=0
    for q in s:
        d.qpos[:]=q[1:1+m.nq]; mujoco.mj_kinematics(m,d); mujoco.mj_comPos(m,d); mujoco.mj_collision(m,d); a,b=d.contact.geom1,d.contact.geom2; x=d.contact.dist
        k=(w[a]&fr[b])|(w[b]&fr[a]); p=min(p,x[k].min() if k.any() else 0); k=(rg[a]&fr[b])|(rg[b]&fr[a]); r=min(r,x[k].min() if k.any() else 0)
    A.append(-1e3*p);B.append(-1e3*r)
for nm,v in(("rod in wall",A),("ring in frame",B)): v=np.array(v); print(nm,"deepest per demo mm: median %.2f p90 %.2f max %.2f; demos >0.5 mm: %d, >1 mm: %d of %d"%(np.median(v),np.percentile(v,90),v.max(),(v>.5).sum(),(v>1).sum(),len(v)))
