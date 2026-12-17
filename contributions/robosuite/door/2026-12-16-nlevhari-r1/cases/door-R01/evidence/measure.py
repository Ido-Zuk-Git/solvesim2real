"""Audit logged step-start forces. Usage: measure.py --out metrics.json RUN [RUN ...].
First run is the seed-0 reference. All SI. No simulation steps or controller edits."""
import argparse, itertools, json, hashlib, tempfile, zlib
from pathlib import Path
import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

def read_model(run):
    with tempfile.TemporaryDirectory() as td:
        f = Path(td)/'saved.mjb'
        f.write_bytes(zlib.decompress(next((run/'log').glob('*.mjb.gz')).read_bytes()))
        return mj.MjModel.from_binary_path(str(f))

def geometry(m,whole=False):
    # Local bounding box includes every visual and collision mesh vertex, or every box corner.
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    result={}
    for b in ([12] if whole else [6,7,8,9,10,11,12,14,16,17,18,19]):
        ids=[13,14] if b==14 else [b]  # fixed mounting frame + hand
        if whole: ids=list(range(12,20))
        verts=[]
        for g in np.where(np.isin(m.geom_bodyid,ids))[0]:
            if m.geom_type[g]==mj.mjtGeom.mjGEOM_MESH:
                i=m.geom_dataid[g]
                xyz=m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i]+m.mesh_vertnum[i]]
            else:
                assert m.geom_type[g]==mj.mjtGeom.mjGEOM_BOX
                xyz=np.array(list(itertools.product([-1,1],repeat=3)))*m.geom_size[g]
            verts.extend((xyz@d.geom_xmat[g].reshape(3,3).T+d.geom_xpos[g]-d.xpos[b])@d.xmat[b].reshape(3,3))
        w=np.ptp(verts,axis=0)
        mass=m.body_mass[ids].sum()
        c=np.average(d.xipos[ids],axis=0,weights=m.body_mass[ids])
        trace=m.body_inertia[ids].sum()+2*m.body_mass[ids]@np.sum((d.xipos[ids]-c)**2,axis=1)
        bound=mass*(w@w)/2
        result[m.body(b).name]=dict(widths=w,mass=mass,trace=trace,bound=bound,ratio=trace/bound,
            com_local=(c-d.xpos[b])@d.xmat[b].reshape(3,3),principal=m.body_inertia[ids])
    return result

def gravity(m,d,q):
    d.qpos[:]=q
    mj.mj_kinematics(m,d)
    mj.mj_comPos(m,d)
    mj.mj_comVel(m,d)
    mj.mj_rne(m,d,0,d.qfrc_bias)
    return d.qfrc_bias[:7].copy()

def pad_terms(m,d):
    # engine_passive.c mj_inertiaBoxFluidModel, projected using work-conjugate Jacobians.
    out=[]
    for b in [17,19]:
        assert m.body(b).name.endswith('_tip')
        I=m.body_inertia[b]
        side=np.sqrt(6*(I.sum()-2*I)/m.body_mass[b])
        v=np.zeros(6)
        mj.mj_objectVelocity(m,d,mj.mjtObj.mjOBJ_BODY,b,v,1)
        a,p=v[:3],v[3:]
        D=side.mean()
        rho,mu=m.opt.density,m.opt.viscosity
        moment=-rho*side*(np.roll(side,1)**4+np.roll(side,2)**4)*abs(a)*a/64
        force=-rho*np.roll(side,1)*np.roll(side,2)*abs(p)*p/2
        jp,jr=np.zeros((2,3,m.nv))
        mj.mj_jacBodyCom(m,d,jp,jr,b)
        R=d.ximat[b].reshape(3,3)
        u=jp[:,4]@R
        w=jr[:,4]@R
        viscous=-np.pi*mu*(D**3*(w@a)+3*D*(u@p))
        out.append(dict(side=side,velocity=v,axis5=w,jac5=u,spin_local=moment,
            spin5=w@moment,linear5=u@force,visc5=viscous,total5=w@moment+u@force+viscous))
    return out

def fixed(m,ref):
    # First physics step of a policy interval: delta is applied to achieved pose.
    # Reconstruct OSC (default_panda.json, osc.py, control_utils.py) independently.
    d=mj.MjData(m)
    q,v,initial,action=ref
    d.qpos[:]=q
    d.qvel[:]=v
    mj.mj_forward(m,d)
    M=np.zeros((m.nv,m.nv))
    mj.mj_fullM(m,M,d.qM)
    M=M[:7,:7]
    j=np.zeros((6,m.nv))
    site=m.site('gripper0_right_grip_site').id
    mj.mj_jacSite(m,d,j[:3],j[3:],site)
    j=j[:,:7]
    a=np.clip(action[:6],-1,1)
    # Fixed base aligned with world. Skew part of incremental rotation is OSC orientation error.
    r=Rotation.from_rotvec(.5*a[3:]).as_matrix()
    rot=(r-r.T)[[2,0,1],[1,2,0]]/2
    goal=150*np.r_[.05*a[:3],rot]-2*np.sqrt(150)*(j@v[:7])
    def osc(M):
        inv=np.linalg.inv(M)
        def lam(J): return np.linalg.pinv(J@inv@J.T)
        task=j.T@np.r_[lam(j[:3])@goal[:3],lam(j[3:])@goal[3:]]
        null=(np.eye(7)-inv@j.T@lam(j)@j).T@M@(10*(initial[:7]-q[:7])-2*np.sqrt(10)*v[:7])
        return dict(task=task,null=null,raw=task+null+d.qfrc_bias[:7])
    terms=pad_terms(m,d)
    air=d.qfrc_fluid[4]
    on=d.qfrc_passive[4]
    rho,mu=m.opt.density,m.opt.viscosity
    m.opt.density=m.opt.viscosity=0
    mj.mj_forward(m,d)
    delta=on-d.qfrc_passive[4]
    m.opt.density,m.opt.viscosity=rho,mu
    # Directly replace just the two tip tensors in the fluid calculation, preserving all motion.
    old=m.body_inertia[[17,19]].copy()
    m.body_inertia[[17,19]]=np.array([80,128,80])*1e-6*.01/3
    mj.mj_passive(m,d)
    small=d.qfrc_fluid[4]
    m.body_inertia[[17,19]]=old
    arm=m.dof_armature[:7]
    return dict(M55=M[4,4],M77=M[6,6],armature=arm,osc=osc(M),
        removing_only_armature7=osc(M-np.diag(np.r_[np.zeros(6),arm[6]])),
        air5=air,passive_difference5=delta,pads=terms,air5_small_tip_tensors=small,
        bias5=d.qfrc_bias[4],pad5=sum(x['total5'] for x in terms))

def analyze(run,ref):
    r=json.loads((run/'run.json').read_text())
    m=read_model(run)
    with np.load(next((run/'log').glob('*.npz'))) as z:
        q,v,u,ap,b,p,con,steps,actions,acc=[z[k] for k in ('qpos','qvel','ctrl','qfrc_actuator','qfrc_bias',
                  'qfrc_passive','qfrc_constraint','step_valid','action','qacc')]
        assert hashlib.sha256(z['integration_state'].astype('<f8').tobytes()).hexdigest()==r['state_hash']
        n=int(steps.sum())
        assert n==len(q)-1 and not steps[-1] and np.all(steps[:-1])
        assert np.array_equal(actions[1:],np.repeat(np.load('cases/door/commands/seed_%04d.npy'%r['seed']),25,axis=0))
        assert np.array_equal(m.actuator_trnid[:7,0],np.arange(7)) and m.joint(4).name=='robot0_joint5'
        assert not m.opt.wind.any() and not m.geom_fluid[:,0].any()
        g=m.geom_bodyid
        g1,g2=z['contact_geom1'],z['contact_geom2']
        arm=lambda i: np.isin(g[i],range(6,20))
        firsts={}
        for name,mask in [('arm',arm(g1)|arm(g2)),('handle',(arm(g1)&(g[g2]==28))|(arm(g2)&(g[g1]==28)))]:
            ix=np.flatnonzero(mask)
            firsts[name]=None
            if len(ix):
                i=ix[0]
                j=np.searchsorted(z['contact_offset'],i,side='right')-1
                firsts[name]=[j,z['time'][j],m.geom(g1[i]).name,m.geom(g2[i]).name]
        hinge=q[:,m.joint('Door_hinge').qposadr[0]]
        assert abs(hinge[-1]-r['scene_metrics']['hinge_angle_rad'])<1e-10
        assert not np.any(z['warning_count'][:n])
    dt=m.opt.timestep
    end=firsts['arm'][0] if firsts['arm'] else n
    U=u[:n,:7]
    d,static=mj.MjData(m),mj.MjData(m)
    G=np.array([gravity(m,static,x) for x in q[:n]])
    E=U-G
    rate=np.diff(E,axis=0)/dt
    j=np.argmax(abs(U[:,4]))
    k=np.argmax(abs(rate[:,4]))
    air=np.empty(n)
    err=np.zeros(4)
    snapshots={}
    samples=set([0,435,500,574,575,750,1000,1250,1500,1750,1858,2000,2250,2500,3000,3500,4000,4500,4999,j,k,k+1])
    for i in range(n):
        d.qpos[:]=q[i]
        d.qvel[:]=v[i]
        d.ctrl[:]=u[i]
        mj.mj_forward(m,d)
        air[i]=d.qfrc_fluid[4]
        ids=m.jnt_bodyid[:7]
        load=m.body_subtreemass[ids,None]*m.opt.gravity
        static_moment=-np.sum(d.xaxis[:7]*np.cross(d.subtree_com[ids]-d.xanchor[:7],load),axis=1)
        err=np.maximum(err,[abs(x-y).max() for x,y in [(d.qfrc_passive,p[i]),(d.qfrc_bias,b[i]),
                                                        (d.qfrc_actuator,ap[i]),(static_moment,G[i])]])
        if i in samples:
            h=d.geom('Door_handle').xpos
            pos=d.site('gripper0_right_grip_site').xpos
            M=np.empty((m.nv,m.nv))
            mj.mj_fullM(m,M,d.qM)
            snapshots[str(i)]=dict(t=i*dt,u5=U[i,4],bias5=b[i,4],gravity5=G[i,4],desired5=E[i,4],
                speed5=v[i,4],air5=air[i],otherpassive5=p[i,4]-air[i],constraint5=con[i,4],
                inertia5=M[4]@acc[i],pad=pad_terms(m,d)[0],grip=pos.copy(),handle=h.copy(),
                separation=np.linalg.norm(h-pos),hinge=hinge[i],latch=q[i,-1])
    # Bound alternate effort conventions. Damping and friction constraints can be counted as losses.
    ef=E[:,4]-m.dof_damping[4]*v[:n,4]+con[:n,4]
    over=abs(U[:,4])>12
    duration=max([sum(1 for _ in t) for val,t in itertools.groupby(over) if val]+[0])*dt
    # Compute a challenge to the rate interpretation if the armature is treated as rotor mass.
    link=ef-m.dof_armature[4]*acc[:n,4]
    del d,static
    return dict(link5_500=link[500],link_slope5_at574=(link[575]-link[574])/dt,seed=r['seed'],hash=r['state_hash'],baseline=r['matches_baseline'],metrics=r['scene_metrics'],
        initial_effort=E[0],geometry=geometry(m),wrist_assembly_at_model_zero=geometry(m,True),fixed=fixed(m,ref),dt=dt,density=m.opt.density,viscosity=m.opt.viscosity,wind=m.opt.wind,
        gear=m.actuator_gear[:7,0],gain=m.actuator_gainprm[:7,0],limits=m.actuator_ctrlrange[:7],friction=m.dof_frictionloss[:7],
        damping=m.dof_damping[:7],first_contact=firsts,peak_abs_U=abs(U).max(0),
        max_ctrl_minus_force=abs(U-ap[:n,:7]).max(),max_forward_error_passive_bias_actuator=err[:3],gravity_check=err[3],
        gt12_steps5=over.sum(),gt12_steps_pre5=over[:end].sum(),longest_over5=duration,
        peak5_row=j,peak_air5_row=np.argmax(abs(air)),peak_air5=abs(air).max(),
        gt12_air_pre5=(abs(air[:end])>12).sum(),peak_abs_desired=abs(E).max(0),desired_gt12_pre5=(abs(E[:end,4])>12).sum(),
        raw_slope5_at574=(U[575,4]-U[574,4])/dt,desired_slope5_at574=rate[574,4],
        with_losses5_500=ef[500],with_losses_slope5_at574=(ef[575]-ef[574])/dt,
        rate_gt1000_steps=(abs(rate)>1000).sum(0),max_rate=abs(rate).max(0),max_rate_row5=k,
        max_rate5=rate[k,4],samples=snapshots,
        ctrl_vs_air_1s_fraction=snapshots['500']['air5']/abs(snapshots['500']['u5']),
        plot_10ms=np.c_[np.arange(0,751,5)*dt,U[:751:5,4],air[:751:5],E[:751:5,4]])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('runs',type=Path,nargs='+')
    args=parser.parse_args()
    with np.load(next((args.runs[0]/'log').glob('*.npz'))) as z:
        ref=z['qpos'][500],z['qvel'][500],z['qpos'][0],z['action'][501]
    result={}
    for run in args.runs:
        s=result[run.name]=analyze(run,ref)
        if run==args.runs[0]:
            assert abs(s['fixed']['osc']['raw'][4]-s['samples']['500']['u5']) < 1e-5
        print(run.name,'peak effort, air, rate, final hinge, OSC at reference',s['peak_abs_U'][4],s['peak_air5'],
              s['max_rate5'],s['metrics']['hinge_angle_rad'],s['fixed']['osc']['raw'][4],flush=True)
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(result,indent=1,allow_nan=False,default=lambda a:a.tolist())+'\n')
