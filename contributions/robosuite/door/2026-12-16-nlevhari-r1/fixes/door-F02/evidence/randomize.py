"""Apply the simulator's dynamics randomization and check necessary support conditions after forward."""
import numpy as np
import json,sys,hashlib
import mujoco as mj
import robosuite
from robosuite.utils.mjmod import DynamicsModder
from robosuite.wrappers.domain_randomization_wrapper import DomainRandomizationWrapper
from pathlib import Path
e=Path(__file__).resolve().parent
r=e.parent/'runs'
label,variant=sys.argv[1:]
assert Path(robosuite.__file__).is_relative_to(json.loads((r/label/'run.json').read_text())['export'])
np.random.seed(0)
env=robosuite.make('Door',robots='Panda',seed=0,use_latch=variant=='locked',has_renderer=False,
                     has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m=env.sim.model._model
panel=m.body('Door_door')
latch=m.body('Door_latch')
nominal=panel.inertia.copy()
a=np.empty(9)
mj.mju_quat2Mat(a,panel.iquat)
ny=a.reshape(3,3)[1,:]
limit=m.geom('Door_panel').size[1]**2
def check(name,draw):
    np.random.seed(52)
    rows=[]
    for i in range(100):
        draw()
        I=panel.inertia.copy()
        A=latch.inertia.copy()
        gap=I.sum()-2*max(I)
        vy=(I.sum()/2-(ny**2)@I)/panel.mass[0]
        rows.append(dict(i=i,I=I.tolist(),ratio=(I/nominal).tolist(),mass=panel.mass[0],
                         triangle=gap,central_y_variance=vy,too_wide=bool(vy+panel.ipos[1]**2>limit),
                         latch_gap=A.sum()-2*max(A)))
    bad=[x for x in rows if x['triangle']<0]
    print(name,'panel',len(bad),'latch',sum(x['latch_gap']<0 for x in rows),'too_wide',sum(x['too_wide'] for x in rows),
          'min_gap',min(x['triangle'] for x in rows),'example',bad[:1])
    if label=='fixed0':
        assert not bad and all(x['latch_gap']>0 and not x['too_wide'] for x in rows)
    (e/f'draws-{label}-{variant}-{name}.json').write_text(json.dumps(rows,indent=1))
    return rows
print(label, variant,'nominal',nominal,'gap',nominal.sum()-2*max(nominal),
      'worst_2pct',.98*(nominal.sum()-max(nominal))-1.02*max(nominal))
mod=DynamicsModder(env.sim,body_names=['Door_door','Door_latch'],geom_names=[],joint_names=[],
                   randomize_mass=False,randomize_position=False,randomize_quaternion=False,
                   randomize_density=False,randomize_viscosity=False)
check('inertia',mod.randomize)
mod.restore_defaults()
assert np.array_equal(panel.inertia,nominal)
wrapper=DomainRandomizationWrapper(env,seed=52,randomize_color=False,randomize_camera=False,
                                    randomize_lighting=False,randomize_dynamics=True)
check('wrapper',wrapper.randomize_domain)
env.close()
