"""A held IIWA and the open door with its handle released from 1.2 radians. Independent of the Panda episode."""
import hashlib, json, sys
from pathlib import Path
import mujoco as mj
import numpy as np
import robosuite

source=json.loads((Path(sys.argv[1])/'run.json').read_text())
assert Path(robosuite.__file__).is_relative_to(source['export'])
np.random.seed(41)
n=200
env=robosuite.make('Door',robots='IIWA',use_latch=True,seed=41,horizon=n,has_renderer=False,
                    has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m,d=env.sim.model._model,env.sim.data._data
assert m.joint('Door_latch_joint').qposadr[0]==m.nq-1 and m.joint('Door_hinge').qposadr[0]==m.nq-2
assert env.lite_physics and env.model_timestep==m.opt.timestep==.002
d.qpos[-2:]=(.25,1.2)
mj.mj_forward(m,d)
M=np.empty((m.nv,m.nv))
mj.mj_fullM(m,M,d.qM)
J=M[-2:,-2:].copy()
latch=m.body('Door_latch').id
assert m.body('Door_door').id==latch-1
def projected(data):
    mj.mj_fullM(m,M,data.qM)
    u=data.qvel[-2:]
    ke=.5*u@M[-2:,-2:]@u
    grav=-(m.body_mass[latch-1:latch+1]@data.xipos[latch-1:latch+1])@m.opt.gravity
    spring=.5*m.jnt_stiffness[-1]*(data.qpos[-1]-m.qpos_spring[-1])**2
    return ke,spring,grav,ke+spring+grav
def touching(data):
    return int(any(x in [latch-1,latch] for x in m.geom_bodyid[data.contact.geom].flat))
if len(sys.argv)>3:
    # Diagnostic only. A common independent initial condition and zero controls for a short free response.
    q0,v0=d.qpos.copy(),d.qvel.copy()
    for div in [1,2,4,8,16]:
        a=d
        mj.mj_resetData(m,a)
        a.qpos[:]=q0
        a.qvel[:]=v0
        m.opt.timestep=.002/div
        tr=[]
        for k in range(125*div+1):
            mj.mj_forward(m,a)
            tr.append([a.time,a.qpos[-1],a.qvel[-1],*projected(a),touching(a)])
            mj.mj_step(m,a)
        t,q,v,ke,spring,grav,energy,con=np.array(tr).T
        i=abs(v).argmax()
        print(json.dumps(dict(dt_ms=2/div,peak_speed=abs(v[i]),t_peak=t[i],q24ms=q[12*div],
                              release_rad=q[0],latch_min=q.min(),max_KE=ke.max(),initial_spring=spring[0],
                              peak_energy_over_initial=(energy-energy[0]).max(),end_delta=energy[-1]-energy[0],
                              contacts=int(con.sum()),warnings=int(sum(a.warning.number)))))
    env.close()
    sys.exit(0)
ctrl=np.zeros((n,env.action_dim))
ctrl[:,-1]=-1
spec=mj.mjtState.mjSTATE_INTEGRATION
state=np.empty(mj.mj_stateSize(m,spec))
digest=hashlib.sha256()
def save():
    mj.mj_getState(m,d,state,spec)
    digest.update(state.tobytes())
save()
record=[]
step=env.sim.step2
def advance():
    step()
    save()
    record.append((d.qpos[-2],d.qpos[-1],d.qvel[-1],touching(d),d.solver_niter.sum()))
env.sim.step2=advance
for a in ctrl:
    _,reward,done,_=env.step(a)
assert done and len(record)==n*25 and np.isfinite(record).all()
hinge,latch_q,vel,contact,it=np.array(record).T
result=dict(task=sys.argv[2],export=source['export'],hash=digest.hexdigest(),seed=41,steps=len(record),
            action_digest=hashlib.sha256(ctrl.tobytes()).hexdigest(),initial_J=J.tolist(),
            peak_speed=abs(vel).max(),latch_min=latch_q.min(),hinge_final=hinge[-1],latch_final=latch_q[-1],
            contact_steps=int(contact.sum()),solver_max=int(it.max()),warnings=int(sum(d.warning.number)),
            success=bool(env._check_success()))
env.close()
print(json.dumps(result,allow_nan=False))
