"""Separate stress experiment. Start opening the Panda at 8s during swing and continue the arm path."""
import gc,sys,json,hashlib
from pathlib import Path
import mujoco as mj
import numpy as np
import robosuite
from probe import columns,sample,spec,summary
e=Path(__file__).resolve().parent
r=e.parent/'runs'
label=sys.argv[1]
src=json.loads((r/label/'run.json').read_text())
assert Path(robosuite.__file__).is_relative_to(src['export'])
start=160
actions=np.load('cases/door/commands/seed_0000.npy')
with np.load(r/label/'log/seed_0000.npz') as log:
    expected=log['integration_state'][start*25].copy()
def stress(div):
    np.random.seed(0)
    env=robosuite.make('Door',robots='Panda',seed=0,horizon=200,use_latch=True,
                       has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False)
    try:
        env.reset()
        m,d=env.sim.model._model,env.sim.data._data
        assert m.opt.timestep==env.model_timestep==.002 and env.lite_physics
        for u in actions[:start]:
            env.step(u)
        state=np.empty(mj.mj_stateSize(m,spec))
        mj.mj_getState(m,d,state,spec)
        assert np.array_equal(expected,state)
        g=m.geom('Door_handle').id
        original=env.sim.step2
        m.opt.timestep=.002/div
        mat=np.zeros(((len(actions)-start)*25*div,len(columns)))
        last=-1
        def substep():
            nonlocal last
            for j in range(div):
                if j: mj.mj_step1(m,d)
                original()
                last+=1
                sample(m,d,g,mat[last])
        env.sim.step2=substep
        for u in actions[start:]:
            cmd=u.copy()
            cmd[-1]=-1
            env.step(cmd)
        assert np.isfinite(mat).all() and last+1==len(mat)
        out=summary(mat,m.opt.timestep,8)
        print(json.dumps(dict(label=label,dt_ms=m.opt.timestep*1000,warnings=int(d.warning.number.sum()),
                              initial=hashlib.sha256(state.tobytes()).hexdigest(),
                              min_latch=mat[:,1].min(),success=bool(env._check_success()),**out)),flush=True)
    finally:
        env.close()
for div in (1,2,4,8,16,32):
    stress(div)
    gc.collect()
