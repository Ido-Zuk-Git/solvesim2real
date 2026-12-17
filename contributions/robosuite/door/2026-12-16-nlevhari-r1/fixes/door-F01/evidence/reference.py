"""Equivalence and cost of the Jacobian update on both supported reference shapes."""
from measure import R,case
import importlib.util,json,timeit
import numpy as np
from types import SimpleNamespace
from pathlib import Path
import robosuite
from robosuite.controllers.parts.controller import Controller
from robosuite.utils.binding_utils import MjSim
def export(where):
    return Path(json.loads((R/where/'run.json').read_text())['export'])
assert Path(robosuite.__file__).resolve().parents[1]==export('fixed0')
spec=importlib.util.spec_from_file_location('before',export('trial0')/'robosuite/controllers/parts/controller.py')
before=importlib.util.module_from_spec(spec);spec.loader.exec_module(before)
sim=MjSim(case.read_model(R/'fixed0'))
dims=dict(ref_pos=(3,),ref_ori_mat=(3,3),ref_pos_vel=(3,),ref_ori_vel=(3,),J_pos=(3,7),J_ori=(3,7),J_full=(6,7))
def stub(n):
    shape=() if n==1 else (n,)
    return SimpleNamespace(sim=sim,num_ref_sites=n,qvel_index=list(range(7)),**{k:np.zeros(shape+v) for k,v in dims.items()})
with np.load(R/'fixed0/log/seed_0000.npz') as z:q=z['qpos'];v=z['qvel']
site='gripper0_right_grip_site'
for n in (1,2):
    a,b=stub(n),stub(n)
    def old():before.Controller._update_single_reference(a,site,0)
    def new():Controller._update_single_reference(b,site,0)
    for x,y in zip(q[::50],v[::50]):
        sim.data.qpos[:]=x;sim.data.qvel[:]=y;sim.forward()
        old();new()
        if n>1:
            before.Controller._update_single_reference(a,'robot0_right_center',1)
            Controller._update_single_reference(b,'robot0_right_center',1)
        for k in dims:assert getattr(a,k).tobytes()==getattr(b,k).tobytes(),k
    print(n,len(q[::50]),'states, all fields byte-identical')
    if n==1:
        print('5000 calls each, old/new seconds',[(timeit.timeit(old,number=5000),timeit.timeit(new,number=5000)) for i in range(5)])
