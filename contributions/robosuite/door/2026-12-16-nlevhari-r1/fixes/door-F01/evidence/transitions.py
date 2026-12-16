"""Adapted from runs/review/probe.py to record transitions. Audit command endpoints in robosuite's enabled, skipped, and mass-varied arm paths."""
import json, os, sys, random, hashlib
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite as suite
from robosuite.utils.mjmod import DynamicsModder
assert Path(suite.__file__).resolve().parents[1] == Path(os.environ['PYTHONPATH'])
task=sys.argv[1]
np.random.seed(11)
random.seed(11)
robot = 'IIWA' if task=='iiwa' else 'Panda'
name = 'ToolHang' if task in ['iiwa','panda'] else 'Lift'
env=suite.make(name,robots=robot,seed=3,has_renderer=False,has_offscreen_renderer=False,
               use_camera_obs=False,hard_reset=False,initialization_noise=None,control_freq=20)
env.reset()
arm=env.robots[0]
m,d=env.sim.model._model,env.sim.data._data
static=mj.MjData(m)
j=np.array(arm.arm_joint_indexes)
dofs=m.jnt_dofadr[j]
roots=m.jnt_bodyid[j]
desc=np.eye(m.nbody,dtype=bool)
for i in range(m.nbody-1,0,-1):
    desc[m.body_parentid[i]] |= desc[i]
weights=desc[roots]*m.body_mass
if task.startswith('mass'):
    # Public modder applies its normal 2 percent mass variation once, prior to the first action.
    mod=DynamicsModder(env.sim, randomize_mass=True,randomize_density=False,randomize_viscosity=False,
                       randomize_position=False,randomize_quaternion=False,randomize_inertia=False,
                       randomize_friction=False,randomize_solref=False,randomize_solimp=False,
                       randomize_stiffness=False,randomize_frictionloss=False,randomize_damping=False,
                       randomize_armature=False)
    np.random.seed(1)
    mod.randomize()
    if task=='mass_const':
        # Hold changed body data and state fixed but refresh compiled constants as a causal control.
        mj.mj_setConst(m,static)
        env.sim.forward()
weights=desc[roots]*m.body_mass
delta_mass=weights.sum(axis=1)-m.body_subtreemass[roots]
kind=mj.mjtState.mjSTATE_INTEGRATION
state=np.empty(mj.mj_stateSize(m,kind))
hasher=hashlib.sha256()
data=[]
step2=env.sim.step2
def watch():
    static.qpos[:]=d.qpos
    mj.mj_kinematics(m,static)
    mj.mj_comPos(m,static)
    mj.mj_comVel(m,static)
    mj.mj_rne(m,static,0,static.qfrc_bias)
    g=static.qfrc_bias[dofs].copy()
    # Independently sum moments around each hinge, including the tool and any fixed bodies.
    dr=weights@d.xipos-weights.sum(axis=1)[:,None]*d.xanchor[j]
    direct=(d.xaxis[j]*np.cross(m.opt.gravity,dr)).sum(axis=1)
    projection=m.body_subtreemass[roots]*(d.xaxis[j]*np.cross(m.opt.gravity,d.subtree_com[roots]-d.xanchor[j])).sum(axis=1)
    t=d.time
    step2()
    mj.mj_getState(m,d,state,kind)
    hasher.update(state.tobytes())
    u=d.qfrc_actuator[dofs].copy()
    data.append((t,u,u-g,g,direct,projection,d.qvel[dofs].copy(),d.qfrc_fluid[dofs].copy(),d.ncon,arm.enabled('right')))
env.sim.step2=watch
low,high=env.action_spec
if task in ('panda','iiwa'):
    actions=np.random.default_rng(123).uniform(np.maximum(low,-.32),np.minimum(high,.32),size=(96,env.action_dim))
    actions[-16:]=0
else:
    actions=np.zeros((8,env.action_dim))
    actions[2:,3:6]=[.75,-.5,.5]
for i,x in enumerate(actions):
    if task=='mass_live' and i==4:
        mod.randomize()
        weights=desc[roots]*m.body_mass
    if task=='resume':
        arm.enable_parts(right=(i!=1))
    obs,reward,done,meta=env.step(x.copy())
t,u,e,g,direct,projection,v,air,n,enabled=map(np.asarray,zip(*data))
assert np.isfinite(u).all() and np.isfinite(v).all()
assert np.allclose(g,direct,atol=1e-10,rtol=0)
rate=abs(np.diff(e,axis=0))/np.diff(t)[:,None]
peak,joint=np.unravel_index(rate.argmax(),rate.shape)
out=dict(task=task,robot=robot,env=name,hand=type(arm.gripper['right']).__name__,
         state_hash=hasher.hexdigest(), actions=hashlib.sha256(actions.tobytes()).hexdigest(),
         steps=len(t),warnings=int(sum(d.warning.number)),peak_speed=abs(v).max(axis=0),max_contacts=n.max(),
         reward=float(reward),peak_u=abs(u).max(axis=0),peak_e=abs(e).max(axis=0),
         air5=abs(air[:,4]).max(),near_limit=(rate>999).sum(),over_limit=(rate>=1000).sum(),
         start_e=e[0],rate=rate.max(),interval=[t[peak],t[peak+1]],joint=joint+1,
         enabled=enabled[peak:peak+2],u_pair=u[peak:peak+2,joint],g_pair=g[peak:peak+2,joint],
         e_pair=e[peak:peak+2,joint],mass_error=delta_mass,body_mass=m.body_mass[roots],
         gravity_sum_error=abs(direct-g).max(),projection_error=abs(projection-g).max(),
         limits=m.actuator_ctrlrange[:7,1].copy())
if task=='resume':
    restart=np.flatnonzero(~enabled[:-1]&enabled[1:])
    assert len(restart)==1
    k=int(restart[0])
    out.update(restart=t[k+1],before=e[k],after=e[k+1],jump=e[k+1]-e[k],resume_rate=max(rate[k]))
    assert np.all(u[~enabled]==u[k])
env.close()
print(json.dumps(out,default=lambda x:x.tolist(),allow_nan=False))
