"""Independently reconstruct the command at every step of the randomized cost run."""
import hashlib, json, os, random
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite as suite
from robosuite.utils.mjmod import DynamicsModder
E=Path(__file__).resolve().parent
ref=json.loads((E.parent/'runs/cost/varied_00B/run.json').read_text())
assert Path(suite.__file__).resolve().parents[1]==Path(os.environ['PYTHONPATH'])==Path(ref['export'])
np.random.seed(0)
random.seed(0)
env=suite.make('Lift',robots='Panda',seed=0,has_offscreen_renderer=False,use_camera_obs=False,has_renderer=False)
env.reset()
arm=env.robots[0]
m,d=env.sim.model._model,env.sim.data._data
mod=DynamicsModder(env.sim,geom_names=[],joint_names=[],randomize_density=False,randomize_viscosity=False,
                   randomize_position=False,randomize_quaternion=False)
np.random.seed(1)
mod.randomize()
static=mj.MjData(m)
idx=m.jnt_dofadr[arm.arm_joint_indexes]
limits=arm.torque_limits[1]
kind=mj.mjtState.mjSTATE_INTEGRATION
state=np.empty(mj.mj_stateSize(m,kind))
digest=hashlib.sha256()
samples=[]
step=env.sim.step2
def collect():
    static.qpos[:]=d.qpos
    mj.mj_forward(m,static)
    step()
    mj.mj_getState(m,d,state,kind)
    digest.update(state.tobytes())
    samples.append((arm.enabled('right'),d.qfrc_actuator[idx],static.qfrc_bias[idx]))
env.sim.step2=collect
low,high=env.action_spec
actions=np.random.default_rng(9).uniform(np.maximum(-.4,low),np.minimum(.4,high),(64,env.action_dim))
actions[48:]=0
assert hashlib.sha256(actions.tobytes()).hexdigest()==ref['action_digest']
for i,u in enumerate(actions):
    arm.enable_parts(right=i!=10)
    env.step(u.copy())
assert digest.hexdigest()==ref['state_hash']
active,u,g=map(np.array,zip(*samples))
command=u-g
rate=abs(np.diff(command,axis=0))/m.opt.timestep
resume=np.where(~active[:-1]&active[1:])[0]
held=np.where(~active)[0]
np.testing.assert_allclose(ref['arms'][0]['E'],abs(command).max(0),atol=1e-10,rtol=0)
assert np.all(u[held]==u[held[0]-1]) and np.all(abs(u)<=limits)
assert np.all(abs(command[active])<=limits+1e-10)
assert rate.max()<1000
print(json.dumps(dict(state_hash=digest.hexdigest(),held=[int(held[0]),int(held[-1])],
    enabled_peak=abs(command[active]).max(0).tolist(),disabled_peak=abs(command[held]).max(0).tolist(),
    max_rate=rate.max(),restart_rate=rate[resume].max(),hold_delta_u=np.ptp(u[held],axis=0).max(),
    warnings=int(d.warning.number.sum())),indent=2))
env.close()
