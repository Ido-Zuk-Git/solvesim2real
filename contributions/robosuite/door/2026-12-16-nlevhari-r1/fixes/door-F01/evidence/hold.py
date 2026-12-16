"""Probe a moving arm, including holding an already saturated motor."""
import os, sys
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite as suite
assert Path(suite.__file__).resolve().parents[1]==Path(os.environ['PYTHONPATH'])
def check(start):
    env=suite.make('Lift',robots='Panda',has_offscreen_renderer=False,use_camera_obs=False,hard_reset=False,seed=0)
    env.reset()
    arm=env.robots[0]
    model,data=env.sim.model._model,env.sim.data._data
    static=mj.MjData(model)
    dofs=model.jnt_dofadr[arm.arm_joint_indexes]
    limits=arm.torque_limits[1]
    end=start+25
    record=[]
    for i in range(170):
        arm.enable_parts(right=not start<=i<end)
        env.sim.step1()
        static.qpos[:]=data.qpos
        mj.mj_forward(model,static)
        target=np.full(7,100. if i<end else -100.)
        arm.part_controllers['right'].run_controller=lambda:target
        arm.control(np.zeros(arm.action_dim))
        env.sim.step2()
        u=data.qfrc_actuator[dofs]
        record.append((u,u-static.qfrc_bias[dofs],static.qfrc_bias[dofs]))
    u,e,g=map(np.array,zip(*record))
    diff=abs(np.diff(e,axis=0))
    rate=diff/model.opt.timestep
    active=np.r_[0:start,end:len(e)]
    drift=abs(g[end-1]-g[start-1])
    print('held steps',start,end-1,'G drift',drift,'U change',np.ptp(u[start-1:end],axis=0).max())
    print('E jump on resume',diff[end-1],'max rate',rate.max(),'violations',np.sum(rate>=1000))
    print('E surplus active',np.max(abs(e[active])-limits),'while disabled',np.max(abs(e[start:end])-limits),
          'motor surplus',np.max(abs(u)-limits),'warnings',data.warning.number.sum())
    assert (u[start:end]==u[start-1]).all() and np.all(abs(u)<=limits)
    assert np.max(abs(e[active])-limits)<1e-10 and rate.max()<1000
    assert np.allclose(diff[end-1],999.999*model.opt.timestep,atol=1e-10,rtol=0)
    env.close()
    del static,model,data,arm,env

check(int(sys.argv[1]))
