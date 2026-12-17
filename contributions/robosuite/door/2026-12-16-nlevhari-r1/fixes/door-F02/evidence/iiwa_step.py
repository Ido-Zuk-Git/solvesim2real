"""Repeat the IIWA timing experiment with the same controls at finer physics steps."""
from pathlib import Path
import numpy as np
import mujoco as mj
import json, sys, gc
import robosuite

ref=json.loads(Path(sys.argv[1]).read_text())
assert Path(robosuite.__file__).is_relative_to(ref['export'])
def run(n):
    np.random.seed(41)
    env=robosuite.make('Door',robots='IIWA',use_latch=True,seed=41,horizon=200,has_renderer=False,
                        has_offscreen_renderer=False,use_camera_obs=False)
    try:
        env.reset()
        m,d=env.sim.model._model,env.sim.data._data
        d.qpos[-2:]=(.25,1.2)
        mj.mj_forward(m,d)
        assert m.opt.timestep==env.model_timestep==.002
        m.opt.timestep=.002/n
        original=env.sim.step2
        first=None
        pairs=set()
        speed=0.
        def substep():
            nonlocal first,speed
            for j in range(n):
                if j:mj.mj_step1(m,d)
                original()
                speed=max(speed,abs(d.qvel[-1]))
                for contact in d.contact:
                    names=[m.geom(g).name for g in contact.geom]
                    if any('Door_' in k for k in names):
                        pairs.add(tuple(names))
                        if first is None:first=[d.time,*d.qpos[-2:]]
        env.sim.step2=substep
        action=np.zeros(env.action_dim)
        action[-1]=-1
        for k in range(200): env.step(action)
        if n==1: assert abs(ref['hinge_final']-d.qpos[-2])<1e-12
        print(json.dumps(dict(step_ms=2/n,first_contact_at_step_end=first,contacts=sorted(pairs),speed=speed,
                              final_hinge=d.qpos[-2],final_latch=d.qpos[-1],success=bool(env._check_success()),
                              warnings=int(sum(d.warning.number))),allow_nan=False),flush=True)
    finally:env.close()
for n in (1,4,16):
    run(n)
    gc.collect()
