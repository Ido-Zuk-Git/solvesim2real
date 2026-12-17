"""Check forces in recorded logs and refine short events with the recorded low-level outputs held fixed."""
import json,sys
from pathlib import Path
import numpy as np
import mujoco as mj
from probe import runs,here,spec,columns,sample,summary
sys.path.insert(0,'sim/tools/lib')
from rlr_log import Log

def event(log,j):
    m=log.model()
    # Dynamics at the outgoing state, with the logged forward solution and contact wrenches.
    d=mj.MjData(m)
    mj.mj_setState(m,d,log.integration_state[j],spec)
    d.ctrl[:]=log.ctrl[j]
    mj.mj_forward(m,d)
    M=np.empty((m.nv,m.nv))
    mj.mj_fullM(m,M,d.qM)
    axis=d.xaxis[-1]
    point=d.xanchor[-1]
    force=log.contact_force_world()
    rows=[]
    contact=0.
    sl=log.contact_slice(j)
    for k in range(sl.start,sl.stop):
        a,b=int(log.contact_geom1[k]),int(log.contact_geom2[k])
        sign=int(m.geom_bodyid[b]==m.nbody-1)-int(m.geom_bodyid[a]==m.nbody-1)
        direct=log.contact_force[k,3:]@log.contact_frame[k].reshape(3,3)
        tau=sign*axis@(np.cross(log.contact_pos[k]-point,force[k])+direct)
        rows.append(dict(pair=[m.geom(i).name for i in (a,b)],force=log.contact_force[k],depth=-log.contact_dist[k],
                         solref=log.contact_solref[k],velocity=log.contact_relvel[k],spindle=tau))
        contact+=tau
    inertial=M[-1,-1]*log.qacc[j,-1]
    coupling=M[-1,-2]*log.qacc[j,-2]
    gravity_and_velocity=-log.qfrc_bias[j,-1]
    residual=inertial+coupling-(log.qfrc_constraint[j,-1]+log.qfrc_passive[j,-1]+gravity_and_velocity)
    return dict(t=log.time[j],rows=rows,alpha=log.qacc[j,-1],omega=log.qvel[j:j+2,-1],
                latch=log.qpos[j:j+2,-1],Jalpha=inertial,coupling=coupling,spring=d.qfrc_spring[-1],air=d.qfrc_fluid[-1],
                negative_bias=gravity_and_velocity,contact=contact,other_constraint=log.qfrc_constraint[j,-1]-contact,
                residual=residual,KE_change=np.diff(log.kinetic_energy[j:j+2])[0],E_change=np.diff(log.mech_energy[j:j+2])[0],
                motor_work=np.diff(log.actuator_work_cum[j:j+2],axis=0).sum())

def inspect(log):
    m=log.model()
    a=log.contact_slot
    g=m.geom('Door_handle').id
    use=(log.contact_geom1==g)|(log.contact_geom2==g)
    normal=np.bincount(a[use],weights=log.contact_force[use,0],minlength=log.T)
    contact=np.linalg.norm(log.contact_force[:,:3],axis=1)
    allmax,point=contact.argmax(),np.where(use,contact,0.).argmax()
    single=np.where(use,log.contact_force[:,0],0.).argmax()
    qsep=log.qpos[:,7]-log.qpos[:,8]
    events=dict(alpha=abs(log.qacc[:-1,-1]).argmax(),summed=normal.argmax(),one=a[single],point=a[point],any=a[allmax])
    phases={}
    for lo,hi in [(0,5.4),(5.4,6.4),(6.4,8.5),(8.5,8.9),(8.9,10)]:
        sl=slice(round(lo*500),round(hi*500))
        phases[str((lo,hi))]=dict(impulse=normal[sl].sum()*.002,peak=normal[sl].max(),contact_steps=(normal[sl]>0).sum(),
                                  iterations=log.solver_niter[sl].mean(),KEmax=log.kinetic_energy[sl].max())
    return dict(kinetic_peak=log.kinetic_energy.max(),energy_change=log.mech_energy[-1]-log.mech_energy[0],
        energy_max_step=abs(np.diff(log.mech_energy)).max(),potential_change=log.potential_energy[-1]-log.potential_energy[0],
        actuator_work=log.actuator_work_cum[-1].sum(),actuator_peak_power=abs(log.actuator_power[:-1].sum(axis=1)).max(),
        peak_control=abs(log.ctrl[:-1]).max(),peak_actuator_force=abs(log.actuator_force[:-1]).max(),
        solver_mean=log.solver_niter[:-1].mean(),solver_max=log.solver_niter[:-1].max(),iterations_limit=m.opt.iterations,
        warnings=log.warning_count[:-1].max(axis=0),min_gap=qsep.min(),final_gap=qsep[-1],latch_min=log.qpos[:,-1].min(),
        latch_max=log.qpos[:,-1].max(),hinge_min=log.qpos[:,-2].min(),max_abs_omega=abs(log.qvel[:,-1]).max(),
        hinge_cross=log.time[np.argmax(log.qpos[:,-2]>.3)],peak_depth=max(-log.contact_dist[use]),all_depth=max(-log.contact_dist),
        point_peak=contact[point],all_peak=contact[allmax],normal_peak=log.contact_force[single,0],summed_peak=normal.max(),
        normal_impulse=normal.sum()*.002,contact_steps=(normal>0).sum(),contact_rows=use.sum(),phases=phases,
        pairs=sorted(set((m.geom(int(i)).name,m.geom(int(j)).name) for i,j in zip(log.contact_geom1,log.contact_geom2))),
        events={name:event(log,j) for name,j in events.items()},indices=events)

def refine(log,j,n):
    m=log.model()
    d=mj.MjData(m)
    g=m.geom('Door_handle').id
    first,last=max(0,j-5),min(j+25,log.T-1)
    h=.002/n
    m.opt.timestep=h
    mj.mj_setState(m,d,log.integration_state[first],spec)
    mat=np.zeros(((last-first)*n,len(columns)))
    for k in range(first,last):
        d.ctrl[:]=log.ctrl[k]
        for i in range(n):
            mj.mj_step1(m,d)
            mj.mj_step2(m,d)
            sample(m,d,g,mat[n*(k-first)+i])
    err=abs(mat[n-1::n,:2]-log.qpos[first+1:last+1,-2:]).max(axis=0)
    m.opt.timestep=.002
    result=summary(mat,h,.002*first)
    result.update(dt_ms=h*1000,start=first*.002,end=last*.002,delta_q_max=err,warnings=sum(d.warning.number))
    return result

def run(path):
    log=Log(path)
    details=inspect(log)
    details['windows']={str(j):[refine(log,j,n) for n in [1,2,4,8,16,32,64,128]] for j in sorted(set(details['indices'].values()))}
    return details

if __name__=='__main__':
    for p in sys.argv[1:]:
        data=run(runs/p)
        (here/('events-'+('demo' if p=='initial/fixed0' else p)+'.json')).write_text(json.dumps(data,default=lambda v:v.tolist(),allow_nan=False,indent=1)+'\n')
        print(p,data['indices'],data['summed_peak'],data['events']['alpha'])
