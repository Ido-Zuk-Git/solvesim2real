"""Independent replay on a run.json export. Hold each controller output for 2 ms.
Refine only the integrator, not the time at which the controller or policy runs.
"""
import sys, os, json, hashlib
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite as suite
from layouts import layout, verify

here=Path(__file__).resolve().parent
runs=here.parent/'runs'
spec=mj.mjtState.mjSTATE_INTEGRATION
columns='hinge latch omega alpha max_normal sum_normal max_force resultant depth count hinge_speed spring constraint bias air'.split()

def alternate(m,name):
    # Compile a scratch inertia element. Copy only its tensor into a diagnostic model.
    for part,v in layout(name).items():
        vals=' '.join(str(x) for x in v['tensor'])
        element=f'<inertial pos="0 0 0" mass="{v["mass"]}" fullinertia="{vals}"/>'
        test=mj.MjModel.from_xml_string(f'<mujoco><worldbody><body><freejoint/>{element}</body></worldbody></mujoco>')
        b=m.body('Door_'+part)
        b.inertia[:]=test.body_inertia[1]
        b.iquat[:]=test.body_iquat[1]
    mj.mj_setConst(m,mj.MjData(m))

def sample(m,d,g,row):
    # qpos/qvel after integration. Remaining fields refer to the outgoing force at the preceding state.
    row[:4]=d.qpos[-2],d.qpos[-1],d.qvel[-1],d.qacc[-1]
    row[10:]=d.qvel[-2],d.qfrc_spring[-1],d.qfrc_constraint[-1],d.qfrc_bias[-1],d.qfrc_fluid[-1]
    if d.ncon:
        f=np.empty(6)
        net=np.zeros(3)
        for i,c in enumerate(d.contact):
            if c.geom1!=g and c.geom2!=g:
                continue
            mj.mj_contactForce(m,d,i,f)
            net+=(1 if c.geom2==g else -1)*(f[:3]@c.frame.reshape(3,3))
            row[4]=max(row[4],f[0])
            row[5]+=f[0]
            row[6]=max(row[6],np.linalg.norm(f[:3]))
            row[8]=max(row[8],-c.dist)
            row[9]+=1
        row[7]=np.linalg.norm(net)

def summary(data,h,origin=0):
    a=dict(zip(columns,data.T))
    result={}
    for field in columns:
        v=a[field]
        i=abs(v).argmax()
        result[field]=[v[i],origin+h*(int(i)+(field in ['hinge','latch','omega','hinge_speed']))]
    block=round(.02/h)
    u=a['sum_normal']
    integ=np.r_[0,u.cumsum()]*h
    result.update(normal_impulse_Ns=integ[-1], max20ms_N=np.max(integ[block:]-integ[:-block])/.02,
                  mean_N=u.mean(),contact_ms=(a['count']>0).sum()*h*1000,
                  final=data[-1,:2].tolist())
    return result

def run(tag,n,seed,source):
    np.random.seed(seed)
    actions=np.load(f'cases/door/commands/seed_{seed:04d}.npy',allow_pickle=False)
    env=suite.make('Door',robots='Panda',seed=seed,horizon=len(actions),use_latch=True,has_renderer=False,
                   has_offscreen_renderer=False,use_camera_obs=False)
    try:
        env.reset()
        m,d=env.sim.model._model,env.sim.data._data
        assert env.lite_physics and m.opt.timestep==env.model_timestep==.002 and env.control_timestep==.05
        if tag in ('compact','distal','ends','outer','inner','panel'):
            alternate(m,tag)
        if tag!='old' and n==1:
            checked=verify(m,'weighted' if tag=='selected' else tag)
            (here/f'geometry-{tag}.json').write_text(json.dumps(checked,indent=2)+'\n')
        # Hold action over 25 low-level controller evaluations and hold ctrl over n steps.
        h=m.opt.timestep/n
        m.opt.timestep=h
        g=m.geom('Door_handle').id
        mat=np.zeros((len(actions)*25*n,len(columns)))
        state=np.empty(mj.mj_stateSize(m,spec))
        digest=hashlib.sha256()
        def store_state():
            mj.mj_getState(m,d,state,spec)
            digest.update(state.tobytes())
        store_state()
        step2=env.sim.step2
        k=0
        def advance():
            nonlocal k
            for i in range(n):
                if i:
                    mj.mj_step1(m,d)
                step2()
                sample(m,d,g,mat[k])
                k+=1
            store_state()
        env.sim.step2=advance
        for action in actions:
            env.step(action)
        assert k==len(mat) and abs(d.time-10)<1e-8 and np.isfinite(mat).all()
        if n==1 and tag in ('old','fit','selected'):
            assert digest.hexdigest()==source['state_hash'], (tag,digest.hexdigest(),source['state_hash'])
        np.save(runs/f'{tag}-{seed}-{n}.npy',mat)
        c=slice(4250*n,4450*n)
        return dict(tag=tag,n=n,seed=seed,step_ms=h*1000,hash=digest.hexdigest(),warnings=int(sum(d.warning.number)),
                    success=bool(env._check_success()),full=summary(mat,h),clip=summary(mat[c],h,8.5))
    finally:
        env.close()

if __name__=='__main__':
    path,tag,ns=sys.argv[1:]
    source=json.loads((Path(path)/'run.json').read_text())
    assert Path(suite.__file__).is_relative_to(source['export'])
    for n in map(int,ns.split(',')):
        details=run(tag,n,int(os.getenv('SEED',source['seed'])),source)
        print(json.dumps(details),flush=True)
        import gc
        gc.collect()
