"""Offline diagnostic of gravity-free command endpoints, interpolation and transfer limits."""
import numpy as np, mujoco as mj
from measure import case,C,R
from hardware import fric
def check(run):
    m=case.read_model(run)
    with np.load(next((run/'log').glob('*.npz'))) as z:
        u=z['ctrl'][:-1,:7]; v=z['qvel'][:-1,:7]; q=z['qpos'][:-1]
        d=mj.MjData(m)
        g=np.array([case.gravity(m,d,x) for x in q])
        e=u-g
        limits=np.array([87]*4+[12]*3)
        assert np.max(abs(e)-limits)<1e-10 and np.max(abs(u)-limits)<=0
        assert m.opt.timestep==.002
        # Construct a 1 kHz piecewise-linear command meeting the rate requirement.
        target=np.empty((len(e)*2-1,7))
        target[0::2]=e
        target[1::2]=(e[1:]+e[:-1])*.5
        rate=abs(np.diff(target,axis=0))/.001
        assert rate.max()<1000 and abs(e[0]).max()<1e-10
        # What if an additional one-pole filter and the identified friction are used?
        y=np.zeros_like(target)
        gain=.001/(.001+1/(2*np.pi*100))
        for i in range(1,len(target)):
            y[i]=y[i-1]+np.clip(gain*(target[i]-y[i-1]),-.999999,.999999)
        motor=y[::2]+g+fric(v)
        speed=abs(v)>np.array([2.175]*4+[2.61]*3)
        print(run.name,'E(0)',max(abs(e[0])),'peak rate',np.max(rate),'peak E surplus',np.max(abs(e)-limits))
        print('filtered max departure',abs(y-target).max(),'plus gravity & friction peak',abs(motor).max(0))
        print('hypothetical motor over range samples',np.sum(abs(motor)>limits,0))
        print('above nominal speed, seconds per joint',speed.sum(0)*.002,'time of peak',abs(v).argmax(0)*.002)
        print('peak abs speed before 1.3s',abs(v[:650]).max(0))
        print('range excursions',np.maximum(q[:,:7].max(0)-m.jnt_range[:7,1],m.jnt_range[:7,0]-q[:,:7].min(0)))
        print('mechanical delta, sum work',np.diff(z['mech_energy'][[0,-1]])[0],z['actuator_work_cum'][-1].sum())
for i in range(3):check(R/f'fixed{i}')
