"""One process per rollout. Load only from the requested export and hash all integration states."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite

def simulate(path,case):
    source=json.loads((Path(path)/'run.json').read_text())
    assert Path(robosuite.__file__).is_relative_to(source['export'])
    task,robot=case.split('-')
    opts={'use_latch':task in ('Locked','Release')} if task in ('Locked','Unlocked','Release') else {}
    seed=0
    np.random.seed(seed)
    horizon=200 if opts else 80
    env=robosuite.make('Door' if opts else task,robots=robot,seed=seed,horizon=horizon,
                       has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,**opts)
    env.reset()
    m,d=env.sim.model._model,env.sim.data._data
    spec=mj.mjtState.mjSTATE_INTEGRATION
    state=np.empty(mj.mj_stateSize(m,spec))
    digest=hashlib.sha256()
    metrics=dict(task=case,seed=seed,export=source['export'],nq=m.nq,act_dim=env.action_dim)
    if opts:
        actions=np.load('cases/door/commands/seed_0000.npy',allow_pickle=False)
        if task=='Release':
            actions=actions.copy()
            actions[160:,-1]=-1
        handle=m.geom('Door_handle').id
        hinge=env.hinge_qpos_addr
        assert actions.shape==(horizon,env.action_dim)
        mat=np.empty((m.nv,m.nv))
        mj.mj_fullM(m,mat,d.qM)
        metrics.update(hinge_J=mat[hinge,hinge],body_centers=m.body_ipos[-2:].tolist(),
                       principal=m.body_inertia[-2:].tolist(),handle_contact_mask=[int(m.geom_contype[handle]),int(m.geom_conaffinity[handle])],
                       handle_group=int(m.geom_group[handle]),latch_dofs=int(m.body('Door_latch').jntnum[0]))
    else:
        assert not any(m.body(i).name.startswith('Door_') for i in range(m.nbody))
        actions=np.random.default_rng(73).uniform(-.35,.35,(horizon,env.action_dim))
    metrics['action_digest']=hashlib.sha256(actions.tobytes()).hexdigest()
    step2=env.sim.step2
    trace=[]
    f=np.empty(6)
    def save():
        mj.mj_getState(m,d,state,spec)
        digest.update(state.tobytes())
    def advance():
        step2()
        save()
        force=depth=0.
        if opts:
            for i,c in enumerate(d.contact):
                if handle in (c.geom1,c.geom2):
                    mj.mj_contactForce(m,d,i,f)
                    force+=f[0]
                    depth=max(depth,-c.dist)
        trace.append((d.qpos[hinge] if opts else 0., abs(d.qvel).max(), d.ncon, force, depth, d.solver_niter.sum()))
    save()
    env.sim.step2=advance
    for a in actions:
        _,reward,done,_=env.step(a)
    assert len(trace)==25*horizon and done and np.isfinite(trace).all()
    q,speed,ncon,load,depth,it=np.array(trace).T
    metrics.update(hash=digest.hexdigest(),steps=len(q),reward=float(reward),success=bool(env._check_success()),
                   peak_normal_N=load.max(),impulse_Ns=load.sum()*m.opt.timestep,max_depth_m=depth.max(),
                   hinge_final=q[-1],hinge_peak=q.max(),peak_abs_qvel=speed.max(),contact_steps=int((ncon>0).sum()),
                   warnings=int(sum(d.warning.number)),solver_max=int(it.max()))
    env.close()
    return metrics

if __name__=='__main__':
    print(json.dumps(simulate(*sys.argv[1:]),allow_nan=False))
