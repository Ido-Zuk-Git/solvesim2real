"""Time-step sensitivity for the separate fixed-handle task, using the same Panda commands."""
from probe import summary,columns,sample,spec
import hashlib,json,gc,sys
from pathlib import Path
import mujoco as mj
import numpy as np
import robosuite

def run(source,n):
    assert Path(robosuite.__file__).is_relative_to(source['export'])
    np.random.seed(0)
    actions=np.load('cases/door/commands/seed_0000.npy')
    env=robosuite.make('Door',robots='Panda',seed=0,horizon=len(actions),use_latch=False,
                       has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False)
    try:
        env.reset()
        m,d=env.sim.model._model,env.sim.data._data
        assert m.body('Door_latch').jntnum[0]==0 and env.hinge_qpos_addr==m.nq-1
        assert m.opt.timestep==env.model_timestep==.002 and env.control_timestep==.05
        g=m.geom('Door_handle').id
        h=.002/n
        m.opt.timestep=h
        data=np.zeros((len(actions)*25*n,len(columns)))
        state=np.empty(mj.mj_stateSize(m,spec))
        digest=hashlib.sha256()
        def record():
            mj.mj_getState(m,d,state,spec)
            digest.update(state.tobytes())
        k=0
        record()
        step2=env.sim.step2
        def advance():
            nonlocal k
            for i in range(n):
                if i:
                    mj.mj_step1(m,d)
                step2()
                sample(m,d,g,data[k])
                k+=1
            record()
        env.sim.step2=advance
        for a in actions:
            env.step(a)
        assert k==len(data) and np.isfinite(data).all()
        if n==1:
            assert digest.hexdigest()==source['hash']
        # sample() records the last qpos (here the hinge) in column 1.
        s=summary(data,h)
        out={key:s[key] for key in ['sum_normal','max_normal','max_force','resultant','depth','normal_impulse_Ns','max20ms_N']}
        j=data[:,5].argmax()
        out.update(step_ms=h*1000,hinge_peak=data[:,1].max(),hinge_final=data[-1,1],hinge_at_peak_load=data[j,1],
                   hinge_speed_at_peak_load=data[j,2],hinge_accel_at_peak_load=data[j,3],contacts_at_peak=data[j,9],
                   state_hash=digest.hexdigest(),warnings=int(sum(d.warning.number)),success=bool(env._check_success()))
        return out
    finally:
        env.close()
if __name__=='__main__':
    source=json.loads(Path(sys.argv[1]).read_text())
    for n in [1,2,4,8,16]:
        print(json.dumps(run(source,n)),flush=True)
        gc.collect()
