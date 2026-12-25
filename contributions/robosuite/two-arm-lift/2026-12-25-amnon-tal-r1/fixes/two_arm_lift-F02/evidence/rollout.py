"""One episode with a fixed random action sequence; the state hash and what the first joint does.
python3 rollout.py ENV[:configuration] ROBOT SEED STEPS   (PYTHONPATH = an export; prints one JSON line, with wall_s of the steps)"""
import sys, json, time, hashlib, resource, numpy as np, robosuite as suite
t,R,seed,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); name,_,c=t.partition(":"); two=name.startswith("TwoArm") and R!="Baxter"
e=suite.make(name,robots=[R]*2 if two else R,**({"env_configuration":c} if c else {}),has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,control_freq=20,horizon=n+1,ignore_done=True,seed=seed)
e.reset(); m,d=e.sim.model._model,e.sim.data._data; lo,hi=e.action_spec; rng=np.random.default_rng(seed); h=hashlib.sha256(); A=[]
for k in range(n):                                         # a new random command every 10 control steps, as in a slow teleoperation
    if k%10==0: a=rng.uniform(np.clip(lo,-1,1),np.clip(hi,-1,1))
    A.append(a)
g=lambda i:m.geom(int(i)).name; pair=tot=0; warm=0; V=[]
bad=0; w=0.0
for a in A:
    t0=time.perf_counter(); e.step(a); w+=time.perf_counter()-t0
    h.update(d.qpos.tobytes()); h.update(d.qvel.tobytes()); tot+=1
    pair+=any({g(x.geom1).split("_",1)[-1],g(x.geom2).split("_",1)[-1]}=={"base_col","link0_collision"} for x in d.contact[:d.ncon])
    V.append(np.abs(d.qvel).max())
print(json.dumps({"env":t,"robot":R,"seed":seed,"hash":h.hexdigest()[:16],"pair_touching":pair/tot,"qpos_robot_joint1":float(d.qpos[m.jnt_qposadr[e.robots[0]._ref_joint_indexes[0]]]),
 "max_abs_qvel":float(max(V)),"warnings":int(sum(x.number for x in d.warning)),"finite":bool(np.isfinite(d.qpos).all()),"wall_s":w,"peak_rss_mb":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}))
