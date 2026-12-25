"""Wipe with the Sawyer, the commands of rollout.py: save the compiled model and every physics state, and profile the step.
python3 wipe_record.py OUT_PREFIX [ROBOT]   (PYTHONPATH = an export)"""
import sys, cProfile, pstats, io, numpy as np, mujoco, robosuite as suite
O=sys.argv[1]; R=sys.argv[2] if len(sys.argv)>2 else "Sawyer"
for s in range(4):
    e=suite.make("Wipe",robots=R,has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,control_freq=20,horizon=201,ignore_done=True,seed=s); e.reset(); m,d=e.sim.model._model,e.sim.data._data
    if s==0: mujoco.mj_saveModel(m,O+".mjb",None)
    lo,hi=e.action_spec; r=np.random.default_rng(s); S=[]; pr=cProfile.Profile()
    for k in range(200):
        if k%10==0: a=r.uniform(np.clip(lo,-1,1),np.clip(hi,-1,1))
        S.append(np.r_[d.qpos,d.qvel,d.ctrl]); pr.enable(); e.step(a); pr.disable()
    np.save(f"{O}_{s}.npy",np.array(S)); b=io.StringIO(); p=pstats.Stats(pr,stream=b); st=p.stats
    f=lambda n,j:sum(v[j] for k,v in st.items() if k[2]==n and k[0].endswith("wipe.py"))
    print(f"| {R} | {s} | {e.collisions}/200 | {len(e.wiped_markers)} | {f('_get_wipe_information',0)} | {1e3*f('reward',3):.0f} | {1e3*(p.total_tt-f('reward',3)):.0f} |")
