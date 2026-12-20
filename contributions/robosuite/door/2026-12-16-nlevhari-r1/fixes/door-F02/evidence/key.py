"""Run the accepted fixed-state and impulse tests on the production logs.
The independent layout verifier covers the different core placements.
"""
from pathlib import Path
import json, sys, copy
import numpy as np
import mujoco as mj
from layouts import verify
sys.path.insert(0,'pjl/cases/door-R02/evidence')
import measure as case
from measure import P,L,rl

E=Path(__file__).resolve().parent
R=E.parent/'runs'
a=rl.Log(R/'base0')
b=rl.Log(R/sys.argv[1])
m,n=a.model(),b.model()
fields='body_mass body_pos body_quat body_parentid geom_bodyid geom_type geom_pos geom_quat geom_size geom_friction geom_fluid geom_contype geom_conaffinity geom_solref geom_solimp jnt_pos jnt_axis jnt_range jnt_stiffness dof_damping dof_armature dof_frictionloss'.split()
for name in fields:
    assert np.array_equal(getattr(m,name),getattr(n,name)),name
for name in ('body_inertia','body_iquat'):
    assert np.array_equal(getattr(m,name)[:-2],getattr(n,name)[:-2])
for name in ['density','viscosity','timestep','gravity','wind','integrator','impratio']:
    assert np.array_equal(getattr(m.opt,name),getattr(n.opt,name))
assert np.array_equal(a.time,b.time) and np.array_equal(a.action,b.action,equal_nan=True)
assert np.array_equal(a.action[1:],np.repeat(np.load('cases/door/commands/seed_0000.npy'),25,axis=0))
assert not m.dof_armature[-2:].any() and not n.geom_fluid[n.geom_bodyid>=n.body(P).id,0].any()
assert a.meta['state_hash']==json.loads(Path('sim/baseline-5ce6643f3092.json').read_text())['0']
assert np.array_equal(m.body_ipos[:-1],n.body_ipos[:-1])
geometry=verify(n,'weighted')
idx=[0,abs(a.qvel[:,-1]).argmax(),3011,abs(a.qvel[:,-2]).argmax(),abs(a.qacc[:-1,-1]).argmax()]
states={}
for label in ('base','latch','panel','both'):
    if label in ('base','both'):
        h=m if label=='base' else n
    else:
        h=rl.load_model(a)
        i=h.body(L if label=='latch' else P).id
        h.body_ipos[i]=n.body_ipos[i]
        h.body_inertia[i]=n.body_inertia[i]
        h.body_iquat[i]=n.body_iquat[i]
        mj.mj_setConst(h,mj.MjData(h))
    states[label]=case.probe(h,a,idx,label=='base')
    J=case.body(h,L)['spindle_kg_m2']
    for t,s in states[label].items():
        assert abs(s['M_kg_m2'][1,1]-J)<1e-12
        assert np.max(abs(s['air_off_Nm']-states['base'][t]['air_off_Nm']))<1e-12
for t in states['base']:
    for key in ['air_Nm','M_kg_m2']:
        assert np.max(abs(sum(k*states[l][t][key] for k,l in zip([1,-1,-1,1],states))))<1e-12
i=abs(a.qpos[:,-1]-b.qpos[:,-1]).argmax()
metrics=dict(metrics=[x.meta['run_result'] for x in [a,b]],equal_fields=fields,identical_actions=True,
             hashes=[x.meta['state_hash'] for x in [a,b]],layout=geometry,history=case.history(json.load(open('sim/version.json'))['commit']),
             body={label:[case.body(h,key) for key in (P,L)] for label,h in [('base',m),('both',n)]},
             gap=[a.time[i],a.qpos[i,-1],b.qpos[i,-1],abs(a.qpos[i,-1]-b.qpos[i,-1])],
             original_balance=case.balance(m,a,idx[-1]),states=states)
(E/(sys.argv[1]+'.json')).write_text(json.dumps(metrics,indent=1,default=lambda x:x.tolist(),allow_nan=False)+'\n')
