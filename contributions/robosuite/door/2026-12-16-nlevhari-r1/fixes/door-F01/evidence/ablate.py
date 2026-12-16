"""Compile one-factor interventions from the logged exports. No edits on disk."""
import sys, io, os, gc, json, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
import numpy as np, mujoco as mj, robosuite
from robosuite.models.robots import Panda
from model import apply,files,parts,arm
from measure import C,E,R,case

def record(path):
    return json.loads((R/path/'run.json').read_text())
fixed=Path(record('fixed0')['export'])
pristine=Path(record('trial0')['export'])
assert Path(robosuite.__file__).resolve().parents[1]==fixed
arm.update(json.loads((E/'fit.json').read_text()))
sys.path.insert(0,str(Path('cases/door').absolute()))
import run
orig={str(fixed/f):(pristine/f).read_text() for f in files}
for f,s in orig.items(): assert apply(s,parts)==Path(f).read_text()
lookup=ET.parse
with np.load(C/'runs/as_is/log/seed_0000.npz') as z:
    ref=z['qpos'][500],z['qvel'][500],z['qpos'][0],z['action'][501]
def test(label,flags):
    def parse(file,*args,**kwargs):
        s=orig.get(os.path.abspath(file)) if isinstance(file,(str,Path)) else None
        return lookup(io.StringIO(apply(s,flags)) if s else file,*args,**kwargs)
    out={}; state=[]
    def setup(env):
        m=env.sim.model._model
        f=case.fixed(m,ref)
        out.update(raw=f['osc']['raw'][4],air=f['air5'],M55=f['M55'],M77=f['M77'],
                   ctrlrange=m.actuator_ctrlrange[:7,1],mass=m.body_mass[5:20])
    def check(env,i,phase,packed):
        d=env.sim.data._data
        if i>0: state.append((d.qfrc_actuator[:7].copy(),d.qfrc_fluid[4],d.qvel[:7].copy(),d.warning.number.sum()))
    rate=Panda.arm_torque_rate_limit if 'drive' in flags else None
    with patch.object(Panda,'arm_torque_rate_limit',rate),patch.object(ET,'parse',parse):
        result=run.run_episode(0,on_step=check,model_hook=setup)
    if label in ('original','all'):
        assert result['state_hash']==record('fixed0' if label=='all' else 'trial0')['state_hash']
    u,air,v,warn=map(np.asarray,zip(*state))
    out.update(result,peak=abs(u).max(0),peak_air5=abs(air).max(),warnings=warn.max(),speed=abs(v).max(0))
    print(label,out['raw'],out['air'],out['peak'][4],out['hinge_angle_rad'],out['state_hash'][:12],flush=True)
    return out
if __name__=='__main__':
    results={}
    for key,config in [('original',[]),('all',parts+['drive'])]+[(x,[x]) for x in parts+['drive']+['link'+str(i) for i in range(1,7)]]+[('bodies',parts[2:]),('model',parts)]:
        results[key]=test(key,config)
        (E/'ablate.json').write_text(json.dumps(results,indent=1,default=lambda x:x.tolist(),allow_nan=False)+'\n')
        gc.collect()
