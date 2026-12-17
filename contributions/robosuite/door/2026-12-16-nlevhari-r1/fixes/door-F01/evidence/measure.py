"""Re-run the case force reconstruction, treating massless frames as parts of their parent."""
from pathlib import Path
import importlib.util, json, sys, itertools, hashlib
import numpy as np
import mujoco as mj
from scipy.spatial.transform import Rotation

C=Path('pjl/cases/door-R01')
E=Path(__file__).resolve().parent
R=E.parent/'runs'
spec=importlib.util.spec_from_file_location('case',C/'evidence/measure.py')
case=importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)
pad=case.pad_terms
def pad_terms(m,d):
    if m.body_mass[17]==0:
        assert not m.body_mass[19]
        return [dict(total5=0,side=None)]*2
    return pad(m,d)
case.pad_terms=pad_terms
def geometry(m,whole=False):
    d=mj.MjData(m); mj.mj_forward(m,d)
    out={}
    for b in ([12] if whole else range(5,20)):
        ids=list(range(12,20)) if whole else [b]
        if not whole and b in [16,18] and not m.body_mass[b+1]: ids.append(b+1)
        if not whole and b==13: continue
        if b==14: ids.append(13)
        mass=m.body_mass[ids].sum()
        if not mass: continue
        v=[]
        for g in np.flatnonzero(np.isin(m.geom_bodyid,ids)):
            i=m.geom_dataid[g]
            if m.geom_type[g]==mj.mjtGeom.mjGEOM_MESH:
                p=m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i]+m.mesh_vertnum[i]]
            else:
                assert m.geom_type[g]==mj.mjtGeom.mjGEOM_BOX
                p=np.array(list(itertools.product([-1,1],repeat=3)))*m.geom_size[g]
            v.extend((p@d.geom_xmat[g].reshape(3,3).T+d.geom_xpos[g]-d.xpos[b])@d.xmat[b].reshape(3,3))
        low,high=np.min(v,0),np.max(v,0)
        center=np.average(d.xipos[ids],axis=0,weights=m.body_mass[ids])
        local=(center-d.xpos[b])@d.xmat[b].reshape(3,3)
        trace=m.body_inertia[ids].sum()+2*m.body_mass[ids]@np.sum((d.xipos[ids]-center)**2,axis=1)
        out[m.body(b).name]=dict(trace=trace,ratio=trace/(mass*np.sum((high-low)**2)/2),mass=mass,
                center=local,low=low,high=high,inside=bool(np.all((local>=low)&(local<=high))))
    return out
case.geometry=geometry

def analyze(run,ref):
    s=case.analyze(run,ref)
    # The case helper includes a demo-only substitution at the end, unused here.
    del s['fixed']['air5_small_tip_tensors'],s['plot_10ms']
    model=case.read_model(run)
    with np.load(next((run/'log').glob('*.npz'))) as z:
        keys=['qvel','qacc','ncon','nefc','solver_niter','warning_count','actuator_power','actuator_work_cum',
              'contact_dist','contact_force','kinetic_energy','potential_energy_moving','mech_energy','efc_force']
        s['ranges']={k:[np.nanmin(z[k]),np.nanmax(z[k])] for k in keys}
        s['actuator_work']=z['actuator_work_cum'][-1]
        s['finger_separation']=np.ptp(z['qpos'][:,7:9],axis=1)[[0,500,1750,2000,-1]]
        ids=model.geom_bodyid
        a,b=ids[z['contact_geom1']],ids[z['contact_geom2']]
        arm=lambda g: np.isin(g,range(6,20))
        mask=((a==28)&arm(b))|((b==28)&arm(a))
        s['handle_normal_peak']=z['contact_force'][mask,0].max(initial=0)
        s['contact_rows']=mask.sum()
        s['door_ids']=[model.body(i).name for i in (26,27,28)]
        s['time_digest']=hashlib.sha256(z['time'].tobytes()).hexdigest()
        s['peak_joint_speeds']=np.abs(z['qvel'][:,:7]).max(0)
        s['peak_accels']=np.abs(z['qacc'][:-1,:7]).max(0)
    return {k:v for k,v in s.items() if k!='samples'}|{'samples':{k:s['samples'][k] for k in ('0','500','574','575','1750','2000','4999')}}
if __name__=='__main__':
    with np.load(C/'runs/as_is/log/seed_0000.npz') as z:
        ref=z['qpos'][500],z['qvel'][500],z['qpos'][0],z['action'][501]
    result={}
    for run in map(Path,sys.argv[2:]):
        s=result[run.name]=analyze(run,ref)
        print(run.name,s['peak_abs_U'][4],s['peak_abs_desired'][4],max(s['max_rate']),s['fixed']['air5'],s['fixed']['osc']['raw'][4],s['metrics']['hinge_angle_rad'],flush=True)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=1,allow_nan=False,default=lambda a:a.tolist())+'\n')
