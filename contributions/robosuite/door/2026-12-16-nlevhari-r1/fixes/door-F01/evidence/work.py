"""Account for pre-contact motion using the same step alignment as the scene logs."""
import numpy as np
import mujoco as mj
from measure import C, R, case
for loc in [C/'runs/as_is',C/'runs/base1',C/'runs/base2',*(R/f'fixed{i}' for i in range(3))]:
    m=case.read_model(loc)
    d=mj.MjData(m)
    with np.load(next((loc/'log').glob('*.npz'))) as z:
        q=z['qpos']; v=z['qvel']
        t=z['time']; end=500
        assert abs(t[end]-1)<1e-9
        fluid=[]
        for x,y in zip(q[:end],v[:end]):
            d.qpos[:]=x;d.qvel[:]=y
            mj.mj_forward(m,d)
            fluid.append(d.qfrc_fluid.copy())
        air=np.array(fluid)
        power=(air*v[:end]).sum(1)
        assert power.max()<1e-10
        def work(tau):
            return (tau[:end]*np.diff(q[:end+1],axis=0)).sum()
        dep=np.diff(z['mech_energy'][[0,end]])[0]
        wa,wp,wc=[work(z[key]) for key in ('qfrc_actuator','qfrc_passive','qfrc_constraint')]
        print(loc.name, '0–1 s work, actuator passive constraint fluid',wa,wp,wc,work(air),'delta mechanical',dep,'residual',dep-wa-wp-wc)
        print('max wrist speed',abs(v[:end+1,5:7]).max(0),'peak KE',z['kinetic_energy'][:end+1].max())
        lim=np.maximum(q[:,:7].max(0)-m.jnt_range[:7,1],m.jnt_range[:7,0]-q[:,:7].min(0))
        print('max position excursion',lim.max(),'end time',t[-1])
