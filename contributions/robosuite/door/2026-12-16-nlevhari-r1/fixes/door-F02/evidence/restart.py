"""Record grip release with normal control. Refine contact at identical incoming state and torque history."""
import numpy as np
import mujoco as mj
import json,sys,hashlib
from pathlib import Path
import robosuite
e=Path(__file__).resolve().parent
r=e.parent/'runs'
label=sys.argv[1]
path=r/label
source=json.loads((path/'run.json').read_text())
assert Path(robosuite.__file__).is_relative_to(source['export'])
actions=np.load('cases/door/commands/seed_0000.npy')
np.random.seed(0)
env=robosuite.make('Door',robots='Panda',use_latch=True,seed=0,horizon=200,has_renderer=False,
                   has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m,d=env.sim.model._model,env.sim.data._data
g=m.geom('Door_handle').id
spec=mj.mjtState.mjSTATE_INTEGRATION
states=np.empty((1000,mj.mj_stateSize(m,spec)))
ctrl=np.empty((1000,m.nu))
qs=np.empty((1000,m.nq))
for a in actions[:160]:
    env.step(a)
step2=env.sim.step2
k=0
def advance():
    global k
    mj.mj_getState(m,d,states[k],spec)
    ctrl[k]=d.ctrl
    step2()
    qs[k]=d.qpos
    k+=1
env.sim.step2=advance
for a in actions[160:]:
    cmd=a.copy()
    cmd[-1]=-1
    env.step(cmd)
assert k==1000
coarse=json.loads((e/f'grip-{label}.jsonl').read_text().splitlines()[0])
assert np.max(abs(qs[-1,-2:]-coarse['final']))<1e-12
np.savez(r/f'inputs-{label}.npz',states=states,ctrl=ctrl,qs=qs)
def simulate(start,end,n):
    h=.002/n
    m.opt.timestep=h
    mj.mj_resetData(m,d)
    mj.mj_setState(m,d,states[start],spec)
    samples=[]
    qerr=0
    f=np.empty(6)
    for i in range(start,end):
        d.ctrl[:]=ctrl[i]
        for j in range(n):
            mj.mj_step1(m,d)
            q,w=d.qpos[-1],d.qvel[-1]
            t=d.time
            mj.mj_step2(m,d)
            contacts=[]
            for idx,c in enumerate(d.contact):
                if g not in (c.geom1,c.geom2): continue
                pair=m.geom(c.geom1 if c.geom2==g else c.geom2)
                mj.mj_contactForce(m,d,idx,f)
                contacts.append(dict(other=pair.name,geom_size=pair.size.tolist(),depth_mm=-1000*c.dist,
                                     normal=f[0],solref=c.solref.tolist()))
            samples.append(dict(t=t,q=q,w=w,alpha=d.qacc[-1],normals=sum(cc['normal'] for cc in contacts),
                                depth_mm=max([0]+[cc['depth_mm'] for cc in contacts]),contacts=contacts))
        qerr=max(qerr,abs(d.qpos-qs[i]).max())
    if n==1:
        assert qerr<1e-10, qerr
    result=dict(dt_ms=1000*h,start=8+.002*start,end=8+.002*end,max_q_diff=qerr,
                input_hash=hashlib.sha256(states[start].tobytes()+ctrl[start:end].tobytes()).hexdigest(),
                impulse=sum(x['normals'] for x in samples)*h,warnings=int(sum(d.warning.number)))
    for key in ('depth_mm','normals','w','alpha'):
        result[key]=max(samples,key=lambda x:abs(x[key]))
    if n==1:
        (r/f'coarse-{label}-{start}.json').write_text(json.dumps(samples,indent=1))
    print(label,start,n,round(result['depth_mm']['depth_mm'],5),round(result['normals']['normals'],4),
          round(result['w']['w'],4),round(result['impulse'],6),qerr,result['warnings'])
    return result
results=[]
for j,end in [(145,180),(250,285),(310,345)]:
    rows=[simulate(j,end,n) for n in (1,2,4,8,16,32,64,128)]
    assert len({x['input_hash'] for x in rows})==1
    results+=rows
(e/f'restart-{label}.json').write_text(json.dumps(results,indent=1))
env.close()
