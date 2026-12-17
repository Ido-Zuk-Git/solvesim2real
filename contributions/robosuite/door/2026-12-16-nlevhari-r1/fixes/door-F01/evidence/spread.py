"""Deterministic force, stability and trajectory checks on a single robosuite export."""
import hashlib, json, os, sys, random
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite as rs
from robosuite.models.robots import Panda
from robosuite.models.grippers import PandaGripper
assert Path(rs.__file__).resolve().parents[1]==Path(os.environ['PYTHONPATH'])
spec={
    'varied':('Lift','Panda','default'),
    'mobile':('Lift','PandaOmron','RethinkGripper'),
    'pair':('TwoArmLift',['Panda','Panda'],'default'),
    'hand':('Stack','Sawyer','PandaGripper'),
    'other':('PickPlaceCan','Sawyer','default'),
    'bare':('NutAssemblySquare','Panda',None),
    'sawyer':('Lift','Sawyer','default'),
}
def simulate(task):
    name,robots,grippers=spec[task]
    np.random.seed(0);random.seed(0)
    opts={'env_configuration':'opposed'} if task=='pair' else {}
    env=rs.make(name,robots=robots,gripper_types=grippers,seed=0,has_offscreen_renderer=False,
                use_camera_obs=False,has_renderer=False,**opts)
    env.reset()
    m,d=env.sim.model._model,env.sim.data._data
    if task=='varied':
        from robosuite.utils.mjmod import DynamicsModder
        mod=DynamicsModder(env.sim,geom_names=[],joint_names=[],randomize_density=False,
                           randomize_viscosity=False,randomize_position=False,randomize_quaternion=False)
        np.random.seed(1)
        mod.randomize()
        static=mj.MjData(m)
        reference=[]
    print('setup',name,robots,grippers,env.action_dim,flush=True)
    part=[]
    for robot in env.robots:
        if isinstance(robot.robot_model,Panda):
            j=np.asarray(robot.arm_joint_indexes)
            part.append((j,m.jnt_bodyid[j],m.jnt_dofadr[j]))
    pads=[i for i in range(m.nbody) if m.body(i).name.endswith(('_joint1_tip','_joint2_tip'))]
    types=[(r.name,type(r.gripper['right']).__name__) for r in env.robots]
    state=mj.mjtState.mjSTATE_INTEGRATION
    a=np.empty(mj.mj_stateSize(m,state),dtype='<f8')
    hash=hashlib.sha256()
    records=[]; forces=[]; rhs=[]; contacts=[]
    step=env.sim.step2
    def watch():
        # mj_step2 leaves step-start kinematics and computed forces in the data.
        if task=='varied':
            static.qpos[:]=d.qpos
            mj.mj_kinematics(m,static);mj.mj_comPos(m,static);mj.mj_comVel(m,static)
            mj.mj_rne(m,static,0,static.qfrc_bias)
            reference.append(static.qfrc_bias.copy())
        step()
        mj.mj_getState(m,d,a,state);hash.update(a.tobytes())
        records.append(d.qvel.copy())
        contacts.append(d.ncon)
        if part:
            forces.append(d.qfrc_actuator.copy())
            rhs.append((d.xaxis.copy(),d.subtree_com.copy(),d.xanchor.copy(),d.qfrc_fluid.copy()))
    env.sim.step2=watch
    low,high=env.action_spec
    actions=np.random.default_rng(9).uniform(np.maximum(-.4,low),np.minimum(.4,high),(64,env.action_dim))
    actions[48:]=0
    if task=='mobile': actions[:,-1]=-1
    for i,u in enumerate(actions):
        if task=='varied':
            env.robots[0].enable_parts(right=i!=10)
        obs,reward,done,meta=env.step(u.copy())
    assert np.isfinite(records).all() and np.isfinite(d.qpos).all()
    results=dict(types=types,task=task,env=name,steps=len(records),state_hash=hash.hexdigest(),
        warnings=int(d.warning.number.sum()),peak_speed=float(np.max(np.abs(records))),
        action_digest=hashlib.sha256(actions.tobytes()).hexdigest(),max_contacts=max(contacts),reward=float(reward),
        pads=m.body_mass[pads].tolist(),arms=[])
    for j,b,v in part:
        axis,com,anchor,fluid=map(np.array,zip(*rhs))
        gravity=m.body_subtreemass[b]*np.sum(np.cross(m.opt.gravity,com[:,b]-anchor[:,j])*axis[:,j],axis=-1)
        if task=='varied':
            gravity=np.array(reference)[:,v]
        force=np.array(forces)[:,v]; E=force-gravity
        rates=abs(np.diff(E,axis=0))/m.opt.timestep
        results['arms'].append(dict(peak=abs(force).max(0).tolist(),E=abs(E).max(0).tolist(),
                air5=float(abs(fluid[:,v[4]]).max()),rate=float(rates.max()),active=int((rates>999).sum()),
                first=float(abs(E[0]).max()),u5over=int((abs(force[:,4])>12).sum())))
    env.close()
    return results
print(json.dumps(simulate(sys.argv[1])))
