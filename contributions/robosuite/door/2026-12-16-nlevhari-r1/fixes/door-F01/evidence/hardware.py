"""Held-out link-side torque and static load checks. SI units. No simulator stepping."""
import numpy as np, mujoco as mj
from scipy.signal import butter,sosfiltfilt
from scipy.special import expit
from measure import R,C,case
from identify import src,score,fields,beta,links,matrix,limits,xyz,qmc
from spectrum import tensor
import json
from model import here,hand,arm
from scipy.spatial.transform import Rotation

def validate(m):
    d=mj.MjData(m)
    for i in range(5,20):
        if i in [13,15,17,19]:
            assert m.body_mass[i]==0 and np.all(m.body_inertia[i]==0)
            continue
        if i<13:
            key=f'link{i-5}'
            desc=arm[key] if i==5 else json.loads((here/'fit.json').read_text())[key]
        else:
            desc=hand['hand' if i==14 else 'leftfinger']
        rot=Rotation.from_rotvec([0,0,{14:np.pi/2,18:np.pi}.get(i,0)]).as_matrix()
        np.testing.assert_allclose(m.body_mass[i],float(desc['mass']))
        np.testing.assert_allclose(m.body_ipos[i],rot@np.fromstring(desc['xyz'],sep=' '),atol=1e-10)
        Q=Rotation.from_quat(np.roll(m.body_iquat[i],-1)).as_matrix()
        error=abs((Q*m.body_inertia[i])@Q.T-rot@tensor(desc)@rot.T).max()
        print(m.body(i).name,'max tensor error',error)
        assert error<2e-7
    print('full arm mass',m.body_mass[5:13].sum(),'Hand mass',m.body_mass[14:20].sum())
    print('separate armature',m.dof_armature[:7])
def rne(m,q,v,a,hand=True):
    d=mj.MjData(m)
    if not hand:
        m.body_mass[13:20]=0
        m.body_inertia[13:20]=0
        mj.mj_setConst(m,d)
    y=np.empty((len(q),7)); t=np.empty(m.nv)
    for i in range(len(q)):
        d.qacc[:]=0
        d.qpos[:7],d.qvel[:7],d.qacc[:7]=q[i],v[i],a[i]
        mj.mj_kinematics(m,d);mj.mj_comPos(m,d);mj.mj_comVel(m,d)
        mj.mj_rne(m,d,1,t)
        # mj_rne accumulates body wrenches only. Cross-check with the full mass matrix.
        y[i]=t[:7]
        if i%100==0:
            acc=d.qacc.copy()
            mj.mj_forward(m,d)
            M=np.empty((m.nv,m.nv))
            mj.mj_fullM(m,M,d.qM)
            np.testing.assert_allclose(t,(M-np.diag(m.dof_armature))@acc+d.qfrc_bias,atol=1e-10)
    return y
def fric(v):
    # Gaz et al., get_FrictionTorque.m
    A=np.array([.54615,.87224,.64068,1.2794,.83904,.30301,.56489])
    b=np.array([.039533,.025882,-.04607,.036194,.026226,-.021047,.0035526])
    k=np.array([5.1181,9.0657,10.136,5.5903,8.3469,17.133,10.336])
    return A*(expit(k*(v+b))-expit(k*b))
def compare(path):
    m=case.read_model(path)
    if path.name=='fixed0':validate(m)
    # Gaz robot logs. Raw samples are unevenly spaced. Filter at 1 Hz as in Sec VI.
    t=np.loadtxt(src/'time'); x=np.arange(0,t.max(),.001)
    assert np.all(np.diff(t)>=0)
    def smooth(name):
        z=np.loadtxt(src/name).reshape(len(t),7)
        z=np.stack([np.interp(x,t,col) for col in z.T],axis=1)
        return sosfiltfilt(butter(4,1,fs=1000,output='sos'),z,axis=0)
    q,v,tau=map(smooth,['positions','velocity','torques'])
    a=np.gradient(v,.001,axis=0)
    q,v,tau,a=[z[1000:-1000:10] for z in [q,v,tau,a]]
    print(path,'excitation samples',len(q))
    for attached in (True,False):
        pred=rne(m,q,v,a,attached)
        print('attached',attached,'rmse w/o, with friction',score(pred-tau),score(pred+fric(v)-tau),
              'per joint with friction',np.mean((pred+fric(v)-tau)**2,axis=0)**.5)
    # NAD static samples. Known payload, center taken at grip site. Symmetric finger displacements cancel.
    m=case.read_model(path); d=mj.MjData(m)
    J=np.zeros((3,m.nv))
    errors=[]; opened=[]
    for f in sorted(src.glob('*.csv')):
        z=np.genfromtxt(f,names=True,delimiter=',')
        col=lambda s:np.stack([z[s+str(k)] for k in range(1,8)],axis=1)
        still=np.max(abs(col('vel')),1)<0.01
        site=m.site('gripper0_right_grip_site').id
        d.qpos[:7]=col('pos')[0]
        mj.mj_forward(m,d)
        initial=d.site_xpos[site,2]
        out=[]; empty=[]
        for pos,tau,fz,width in zip(col('pos')[still],col('tau')[still],z['force_z'][still],z['gripper_width'][still]):
            d.qpos[:7]=pos
            mj.mj_forward(m,d)
            if width==1:
                empty.append(d.qfrc_bias[:7]-tau)
            # force_z is a trial label, also present before grasp and after set-down.
            if width<.5 and d.site_xpos[site,2]>initial+.05:
                mj.mj_jacSite(m,d,J,None,site)
                out.append((d.qfrc_bias-fz*J[2])[:7]-tau)
        print(f.name,'held',len(out),score(np.array(out)),'open',len(empty),score(np.array(empty)))
        errors.extend(out); opened.extend(empty)
    for label,values in [('held',errors),('open',opened)]:
        print(label,'static RMSE',score(np.array(values)),np.mean(np.square(values),axis=0)**.5)
    del d
    # Independent M and G data across alternative poses, without the removable tool or joint armature.
    d=mj.MjData(m); m.body_mass[13:20]=0; m.body_inertia[13:20]=0; mj.mj_setConst(m,d)
    bounds=np.array([xyz(limits[j],('lower','upper')) for j in limits])
    poses=qmc.scale(qmc.Sobol(7,seed=1).random_base2(10),*bounds.T)
    mass,gravity=matrix(poses)
    ref=np.concatenate([beta(fields('gaz')[k]) for k in links])
    M=np.zeros((m.nv,m.nv))
    mats=[]; gs=[]
    for pos in poses:
        d.qpos[:7]=pos
        mj.mj_forward(m,d)
        mj.mj_fullM(m,M,d.qM)
        mats.append(M[:7,:7]-np.diag(m.dof_armature[:7]))
        gs.append(d.qfrc_bias[:7].copy())
    for refval,actual in [(mass@ref,np.ravel(mats)),(gravity@ref,np.ravel(gs))]:
        print('RMSE, relative',score(refval-actual),score(refval-actual)/score(refval))
if __name__=='__main__':
    for path in [C/'runs/as_is',R/'fixed0']: compare(path)
