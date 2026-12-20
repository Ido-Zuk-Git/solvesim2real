"""Reproduce door-R02 from two recorded runs. No stepping or scene changes.
python measure.py AS_IS CORRECTED --out REPORT --trace CSV
"""
import argparse
import csv
import json
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import mujoco as mj
from cores import cores

sys.path.insert(0, 'sim/tools/lib')
import rlr_log as rl

P, L = "Door_door", "Door_latch"
def history(pin):
    path='robosuite/models/assets/objects/door_lock.xml'
    def git(*args):
        return subprocess.check_output(['git','-C','sim/robosuite',*args],text=True)
    def tags(ref,file=path):
        xml=ET.fromstring(git('show',ref+':'+file))
        return {name:xml.find(f".//body[@name='{name}']/inertial").attrib
                for name in ['frame','door','latch']}
    log=git('log','--format=%H %s','--follow',pin,'--',path).splitlines()
    current=tags(pin)
    return dict(file_log=log,tags=current,
                unchanged_from_first_file_revision=tags(log[-1].split()[0])==current,
                unlocked_same_tags=tags(pin,path.replace('door_lock','door'))==current)

def rotation(q):
    r = np.empty(9)
    mj.mju_quat2Mat(r, q)
    return r.reshape(3, 3)

def bounds(m, b):
    # Project each convex primitive onto the three coordinate axes.
    lo, hi, parts = [], [], {}
    for i in np.flatnonzero(m.geom_bodyid == b.id):
        g = m.geom(i)
        r = rotation(g.quat)
        if g.type[0] == mj.mjtGeom.mjGEOM_BOX:
            extent = abs(r) @ g.size
        else:
            assert g.type[0] == mj.mjtGeom.mjGEOM_CYLINDER
            extent = np.linalg.norm(r[:, :2], axis=1)*g.size[0] + abs(r[:,2])*g.size[1]
        lo.append(g.pos-extent)
        hi.append(g.pos+extent)
        parts[g.name] = [lo[-1],hi[-1]]
    return np.min(lo,0), np.max(hi,0), parts

def supported(m, demo):
    # Each sub-box lies in one convex primitive iff all eight corners do.
    checks = []
    for name, target in [(P,['Door_panel']*2),(L,['Door_handle',('Door_latch_tip','Door_latch'),'Door_handle_base'])]:
        for c,h,part in zip(demo[name]['centers_m'],demo[name]['half_m'],target,strict=True):
            mn,mx=np.array(c)-h,np.array(c)+h
            if isinstance(part,tuple):
                # Split through the center where tip overlaps rectangular tongue.
                x0=mx.copy(); x0[0]=c[0]
                x1=mn.copy(); x1[0]=c[0]
                pieces=[(mn,x0,part[0]),(x1,mx,part[1])]
            else:
                pieces=[(mn,mx,part)]
            for u,v,geom in pieces:
                g=m.geom(geom)
                corners=np.array(np.meshgrid(*zip(u,v))).reshape(3,-1).T
                local=(corners-g.pos)@rotation(g.quat)
                if g.type[0]==mj.mjtGeom.mjGEOM_BOX:
                    margin=(g.size-abs(local)).min()
                else:
                    margin=min(g.size[0]-np.linalg.norm(local[:,:2],axis=1).max(),
                               g.size[1]-abs(local[:,2]).max())
                assert margin > -1e-12
                checks.append(dict(geom=geom,lower=u,upper=v,min_clearance_m=margin))
    return checks

def separation(m,demo):
    """Positive separating intervals for every pair, for any spindle angle."""
    p,l=demo[P],demo[L]
    pc,ph,lc,lh=[np.array(b[key]) for b in (p,l) for key in ('centers_m','half_m')]
    origin=m.body(L).pos
    assert np.allclose(m.body(L).quat,[1,0,0,0])
    assert np.allclose(m.jnt_axis[-1],[0,1,0]) and not m.jnt_pos[-1].any()
    # Quantify why independent containment was insufficient for the old witness.
    old=np.array([.190,.018,.285])
    c=np.array(p['centroid_m'])
    overlap=np.minimum(c+old,origin+lc[2]+lh[2])-np.maximum(c-old,origin+lc[2]-lh[2])
    assert (overlap>0).all()
    variance=p['fractions'] @ ((pc-c)**2+ph**2/3)
    assert np.allclose(variance,old**2/3,rtol=0,atol=1e-16)
    # The lever and tip stay outside the panel in y. The entire base
    # cylinder is rotationally invariant about y and clears both blocks in x.
    base=m.geom('Door_handle_base')
    assert np.allclose(base.pos[[0,2]],0) and np.isclose(abs(rotation(base.quat)[1,2]),1)
    gaps=dict(panel_blocks_x=pc[1,0]-ph[1,0]-pc[0,0]-ph[0,0],
              base_cylinder_panel_x=min(pc[:,0]-ph[:,0])-origin[0]-base.size[0],
              lever_panel_y=min(pc[:,1]-ph[:,1])-origin[1]-lc[0,1]-lh[0,1],
              tip_panel_y=origin[1]+lc[1,1]-lh[1,1]-max(pc[:,1]+ph[:,1]))
    # The latch's internal separations are invariant in its own frame.
    for i,j,k,key in [(0,2,1,'lever_base_y'),(1,2,0,'tip_base_x'),(0,1,1,'lever_tip_y')]:
        gaps[key]=abs(lc[i,k]-lc[j,k])-lh[i,k]-lh[j,k]
    assert min(gaps.values())>0
    return dict(previous_single_block_overlap_at_zero_m=overlap,
                previous_half_m=old,split_offsets_m=pc-c,central_variances_m2=variance,
                all_angle_gaps_m=gaps)

def body(m,name):
    b=m.body(name)
    mass=b.mass[0]
    r=rotation(b.iquat)
    I=(r*b.inertia)@r.T
    cov=(np.trace(I)/2*np.eye(3)-I)/mass
    mean2=np.diag(cov)+b.ipos**2
    lo,hi,parts=bounds(m,b)
    result=dict(mass_kg=mass,center_m=b.ipos,principal_kg_m2=b.inertia,principal_axes_columns=r,
        inertia_at_center_kg_m2=I,central_covariance_m2=cov,raw_second_moment_m2=mean2,
        rms_from_coordinate_planes_m=np.sqrt(mean2),bounds_m=[lo,hi],parts_m=parts,
        abs_envelope_m=np.maximum(abs(lo),abs(hi)),box_sides_m=np.sqrt(12*(sum(b.inertia)/2-b.inertia)/mass),
        worst_second_moment_excess_m2=mean2-np.maximum(lo**2,hi**2))
    if name==L:
        assert np.allclose(m.jnt_pos[-1],0) and np.allclose(m.jnt_axis[-1],[0,1,0])
        assert max(abs(lo[0]),abs(hi[0]))<=.15+1e-14 and max(abs(lo[2]),abs(hi[2]))<=.026
        J=I[1,1]+mass*(b.ipos[0]**2+b.ipos[2]**2)
        limit=mass*(.15**2+.026**2)
        result.update(spindle_kg_m2=J,bound_kg_m2=limit,ratio=J/limit,
                      required_radius_rms_m=np.sqrt(J/mass),envelope_radius_m=np.sqrt(limit/mass))
    else:
        assert np.allclose(lo,-hi)
        result.update(panel_ratio=np.sqrt(mean2[1])/hi[1],hinge_body_kg_m2=I[2,2]+mass*np.sum((b.ipos-m.jnt_pos[-2])[:2]**2))
    return result

def state(m,d,log,j):
    d.qpos[:]=log.qpos[j]
    d.qvel[:]=log.qvel[j]
    d.ctrl[:]=log.ctrl[j]
    mj.mj_forward(m,d)
    M=np.empty((m.nv,m.nv))
    mj.mj_fullM(m,M,d.qM)
    return M[-2:,-2:]

def fluid_parts(m,d,name):
    # MuJoCo 3.9.0 engine_passive.c mj_inertiaBoxFluidModel, L966-1016.
    b=m.body(name)
    wv=np.empty(6)
    mj.mj_objectVelocity(m,d,mj.mjtObj.mjOBJ_BODY,b.id,wv,1)
    assert not m.opt.wind.any()
    w,v=wv[:3],wv[3:]
    box=np.sqrt(12*(sum(b.inertia)/2-b.inertia)/b.mass[0])
    diam=box.mean()
    rho,mu=m.opt.density,m.opt.viscosity
    f=-3*np.pi*diam*mu*v - rho/2*(np.prod(box)/box)*abs(v)*v
    t=-np.pi*diam**3*mu*w-rho/64*box*((box**4).sum()-box**4)*abs(w)*w
    r=d.ximat[b.id].reshape(3,3)
    q=np.zeros(m.nv)
    mj.mj_applyFT(m,d,r@f,r@t,d.xipos[b.id],b.id,q)
    R=d.xmat[b.id].reshape(3,3)
    # Independent projection in the panel frame at the measured pose.
    panel=d.xmat[m.body(P).id].reshape(3,3)
    axes=panel.T@r
    F,G=axes@f,axes@t
    terms={}
    for j,key,axis in [(-2,'hinge',2),(-1,'spindle',1)]:
        if name==P and key=='spindle':
            assert q[j]==0
            continue
        lever=panel.T@(d.xipos[b.id]-d.xanchor[j])
        assert np.allclose(panel.T@d.xaxis[j],np.eye(3)[axis])
        moment=np.cross(lever,F)[axis]
        assert abs(moment+G[axis]-q[j])<1e-12
        terms[key]=dict(arm_panel_m=lever,force_moment_Nm=moment,couple_Nm=G[axis])
    return dict(force_body_N=R.T@r@f,couple_body_Nm=R.T@r@t,projected_Nm=q[-2:],
                mean_side_m=diam,velocity_principal_m_s=v,omega_principal_rad_s=w,
                force_principal_N=f,couple_principal_Nm=t,principal_to_panel=axes,
                force_panel_N=F,couple_panel_Nm=G,joint_terms=terms)

def probe(m,log,js,verify=False):
    d=mj.MjData(m)
    rec={}
    for j in js:
        M=state(m,d,log,j)
        passive=d.qfrc_passive[-2:].copy()
        air=d.qfrc_fluid[-2:].copy()
        p,l=[fluid_parts(m,d,n) for n in (P,L)]
        assert np.max(abs(air-p['projected_Nm']-l['projected_Nm'])) < 1e-12
        rho,mu=m.opt.density,m.opt.viscosity
        m.opt.density=m.opt.viscosity=0
        mj.mj_forward(m,d)
        dry=d.qfrc_passive[-2:].copy()
        m.opt.density,m.opt.viscosity=rho,mu
        assert np.max(abs(passive-dry-air))<1e-12
        if verify:
            assert np.max(abs(passive-log.qfrc_passive[j,-2:])) < 1e-12
        rec[f'{log.time[j]:.3f}']=dict(row=j,q_rad=log.qpos[j,-2:],velocity_rad_s=log.qvel[j,-2:],
            acceleration_rad_s2=log.qacc[j,-2:],M_kg_m2=M,M_times_logged_acceleration_Nm=M@log.qacc[j,-2:],
            spindle_term_Nm=M[1,1]*log.qacc[j,-1],passive_Nm=passive,air_off_Nm=dry,air_Nm=air,
            panel_air=p,latch_air=l)
    return rec

def balance(m,a,j):
    d=mj.MjData(m)
    M=state(m,d,a,j)
    R=d.xmat[-1].reshape(3,3)
    k=a.contact_slice(j)
    assert k.stop-k.start==1 and m.geom(a.contact_geom2[k.start]).name=='Door_handle'
    assert not a.contact_force[k.start,3:].any()
    point=R.T@(a.contact_pos[k.start]-d.xpos[-1])
    force=R.T@a.contact_force_world()[k.start]
    moment=np.cross(point,force)[1]
    center=m.body_ipos[-1]
    weight=R.T@m.opt.gravity*m.body_mass[-1]
    grav=np.cross(center,weight)[1]
    fluid=fluid_parts(m,d,L)
    air=np.cross(center,fluid['force_body_N'])[1]+fluid['couple_body_Nm'][1]
    # Use the logged row, not a solver rerun, for the constraint forces.
    q=slice(a.efc_offset[j],a.efc_offset[j+1])
    assert np.array_equal(a.efc_type[q],d.efc_type) and np.array_equal(a.efc_id[q],d.efc_id)
    jac=np.empty((d.nefc,m.nv))
    if mj.mj_isSparse(m):
        mj.mju_sparse2dense(jac,d.efc_J,d.efc_J_rownnz,d.efc_J_rowadr,d.efc_J_colind)
    else:
        jac[:]=d.efc_J.reshape(jac.shape)
    torque=jac[:,-1]*a.efc_force[q]
    by_type={mj.mjtConstraint(int(t)).name:torque[d.efc_type==t].sum() for t in np.unique(d.efc_type)}
    friction=by_type['mjCNSTR_FRICTION_DOF']
    assert abs(moment-by_type['mjCNSTR_CONTACT_ELLIPTIC'])<1e-10
    assert abs(torque.sum()-a.qfrc_constraint[j,-1])<1e-10
    assert abs(air-d.qfrc_fluid[-1])<1e-12
    # Net bearing force from translation of latch COM.
    d.qacc[:]=a.qacc[j]
    jp=np.empty((3,m.nv)); jdot=np.empty_like(jp)
    mj.mj_jacBodyCom(m,d,jp,None,m.nbody-1)
    mj.mj_jacDot(m,d,jdot,None,d.xipos[-1],m.nbody-1)
    accel=R.T@(jp@d.qacc+jdot@d.qvel)
    reaction=m.body_mass[-1]*accel-force-weight-fluid['force_body_N']
    residual=M@a.qacc[j,-2:]+a.qfrc_bias[j,-2:]-a.qfrc_constraint[j,-2:]-a.qfrc_passive[j,-2:]
    assert not a.qfrc_actuator[j,-2:].any() and max(abs(residual))<1e-6
    return dict(row=j,time_s=a.time[j],geom_pair=[m.geom(i).name for i in (a.contact_geom1[k.start],a.contact_geom2[k.start])],
        pad_point_m=point,pad_force_N=force,pad_moment_Nm=moment,pad_angular_impulse_Nms=moment*m.opt.timestep,
        weight_N=weight,gravity_moment_Nm=grav,bearing_force_N=reaction,air=fluid,
        air_total_Nm=air,friction_Nm=friction,spring_Nm=d.qfrc_spring[-1],constraint_Nm=by_type,
        bias_Nm=a.qfrc_bias[j,-1],velocity_bias_Nm=a.qfrc_bias[j,-1]+grav,
        hinge_coupling_Nm=M[1,0]*a.qacc[j,-2],spindle_term_Nm=M[1,1]*a.qacc[j,-1],
        bound_on_spindle_term_Nm=abs(a.qacc[j,-1])*.0023176,residual_Nm=residual)

def main(args):
    a,b=[rl.Log(path) for path in (args.base,args.demo)]
    m,n=a.model(),b.model()
    assert a.names['dof'][-2:]==['Door_hinge:0','Door_latch_joint:0']
    assert np.array_equal(a.time,b.time) and np.array_equal(a.action,b.action,equal_nan=True)
    fields='body_mass body_ipos body_pos body_quat body_parentid geom_bodyid geom_type geom_pos geom_quat geom_size geom_friction geom_fluid geom_contype geom_conaffinity jnt_pos jnt_axis jnt_range jnt_stiffness dof_damping dof_armature dof_frictionloss'.split()
    for key in fields:
        assert np.array_equal(getattr(m,key),getattr(n,key)), key
    assert np.array_equal(m.body_inertia[:-2],n.body_inertia[:-2])
    assert np.array_equal(m.body_iquat[:-2],n.body_iquat[:-2])
    assert m.opt.density==n.opt.density and m.opt.viscosity==n.opt.viscosity
    assert m.nbody==m.body(L).id+1 and m.body(L).parentid[0]==m.body(P).id
    assert not m.geom_fluid[m.geom_bodyid>=m.body(P).id,0].any()
    audit=dict(equal_fields=fields,identical_actions=True,identical_times=True,
        dofs=a.names['dof'][-2:],dt_s=m.opt.timestep,armature=m.dof_armature[-2:],
        axes=m.jnt_axis[-2:],anchors=m.jnt_pos[-2:],limits=m.jnt_range[-2:],latch_offset_m=m.body_pos[-1],
        frictionloss=m.dof_frictionloss[-2:],stiffness=m.jnt_stiffness[-2:],damping=m.dof_damping[-2:],
        rho_kg_m3=m.opt.density,viscosity_Pa_s=m.opt.viscosity,gravity_m_s2=m.opt.gravity,
        direct_door_actuator_max_Nm=np.max(abs(a.qfrc_actuator[:-1,-2:])),wind_m_s=m.opt.wind)
    frame=m.body('Door_frame')
    slot=list(a.key_body_ids).index(frame.id)
    audit.update(frame_dofs=frame.dofnum[0],frame_max_speed_m_s=np.max(np.linalg.norm(a.body_vel_lin[:,slot],axis=1)),
                 frame_max_angular_speed_rad_s=np.max(np.linalg.norm(a.body_vel_ang[:,slot],axis=1)))
    bodies={tag:{name:body(model,name) for name in (P,L)} for tag,model in [('as_is',m),('demo',n)]}
    design=cores()
    for name,spec in design.items():
        test=bodies['demo'][name]
        assert spec['mass_kg']==test['mass_kg'] and np.allclose(test['center_m'],spec['centroid_m'])
        spec['max_tensor_error_kg_m2']=np.max(abs(spec['inertia_kg_m2']-test['inertia_at_center_kg_m2']))
        assert spec['max_tensor_error_kg_m2']<1e-10
    j=int(np.argmax(abs(a.qacc[:-1,-1])))
    k=int(np.argmax(abs(a.qvel[:,-1])))
    jh=int(np.argmax(abs(a.qvel[:,-2])))
    js=[0,k,3011,jh,j]
    assert j==4363 and k==2861
    variants={'as_is':m,'demo':n}
    for label,name in [('latch_only',L),('panel_only',P)]:
        h=rl.load_model(a)
        i=h.body(name).id
        h.body_inertia[i]=n.body_inertia[i]
        h.body_iquat[i]=n.body_iquat[i]
        mj.mj_setConst(h,mj.MjData(h))
        variants[label]=h
    fixed={tag:probe(model,a,js,tag=='as_is') for tag,model in variants.items()}
    for tag,rows in fixed.items():
        inertia=bodies['demo' if tag in ('latch_only','demo') else 'as_is'][L]['spindle_kg_m2']
        for s,row in rows.items():
            assert abs(row['M_kg_m2'][1,1]-inertia)<1e-12
            assert np.max(abs(row['air_off_Nm']-fixed['as_is'][s]['air_off_Nm']))<1e-12
    for s in fixed['as_is']:
        for field in ['air_Nm','M_kg_m2']:
            err=sum(sign*fixed[label][s][field] for label,sign in [('as_is',1),('demo',1),('latch_only',-1),('panel_only',-1)])
            assert np.max(abs(err))<1e-12
    metrics={}
    for run,log,tag in [(args.base,a,'as_is'),(args.demo,b,'demo')]:
        r=json.loads((run/'run.json').read_text())
        metrics[tag]={field:r[field] for field in ('state_hash','matches_baseline','scene_metrics','seed','commit','engine_version')}
        idx=int(np.argmax(abs(log.qacc[:-1,-1])))
        metrics[tag].update(peak_latch_accel_rad_s2=log.qacc[idx,-1],peak_at_s=log.time[idx],warnings=np.max(log.warning_count[:-1]))
    delta=int(np.argmax(abs(a.qpos[:,-1]-b.qpos[:,-1])))
    metrics['max_latch_gap']=dict(time_s=a.time[delta],row=delta,as_is_rad=a.qpos[delta,-1],
                                 demo_rad=b.qpos[delta,-1],gap_rad=a.qpos[delta,-1]-b.qpos[delta,-1])
    report=dict(units='SI. Joint arrays ordered hinge, spindle. Vectors are body xyz unless stated.',
                audit=audit,history=history(metrics['as_is']['commit']),geometry=bodies,
                demo_cores=design,coverage=supported(m,design),separation=separation(m,design),
                runs=metrics,baseline_peak_balance=balance(m,a,j),fixed_baseline_states=fixed,
                actual_demo_states=probe(n,b,js,True))
    args.out.write_text(json.dumps(report,indent=2,allow_nan=False,default=lambda v:v.tolist())+'\n')
    with args.trace.open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['t_s']+[tag+'_'+q for tag in ['as_is','demo'] for q in
            ['hinge_rad','latch_rad','latch_speed_rad_s','latch_acceleration_rad_s2','spindle_term_Nm']])
        for i in range(a.T-1):
            row=[a.time[i]]
            for log,tag in [(a,'as_is'),(b,'demo')]:
                row.extend([*log.qpos[i,-2:],log.qvel[i,-1],log.qacc[i,-1],
                            log.qacc[i,-1]*bodies[tag][L]['spindle_kg_m2']])
            writer.writerow(row)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('base',type=Path)
    ap.add_argument('demo',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--trace',type=Path,required=True)
    main(ap.parse_args())
