"""Offline constrained identification of inertial properties. No task or controller data."""
import json, struct
from pathlib import Path
import numpy as np
from scipy.linalg import block_diag
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
from scipy.stats import qmc
import quadprog
from model import arm, fields, limits, src, here
from spectrum import tensor

def xyz(d,keys):
    return np.array([float(d[k]) for k in keys])
def moments(m,c,I):
    # mass, first moments and second raw moments
    s = .5*I.trace()*np.eye(3)-I+m*np.outer(c,c)
    return np.r_[m,m*c,s.diagonal(),s[0,1],s[0,2],s[1,2]]
def unpack(beta):
    m=beta[0]
    c=beta[1:4]/m
    a,b,d,e,f,g=beta[4:]
    s=np.array([[a,e,f],[e,b,g],[f,g,d]])-m*np.outer(c,c)
    return m,c,np.eye(3)*s.trace()-s
def beta(d):
    return moments(float(d['mass']),np.fromstring(d['xyz'],sep=' '),tensor(d))
links=['link'+str(i) for i in range(1,8)]
joints=['joint'+str(i) for i in range(1,8)]
axes=fields('axes')
assert axes==fields('fr_axes')
def matrix(q):
    # For a local point p, Jv = J0 + Jx*p.x + Jy*p.y + Jz*p.z.
    # Each point contributes Jv.T Jv to M per kg and g*Jv[z,:] to holding torque.
    n=len(q)
    R=np.broadcast_to(np.eye(3),(n,3,3))
    pos=np.zeros((n,7,3))
    z=np.zeros_like(pos)
    A=np.zeros((n,7,7,70)); G=np.zeros((n,7,70))
    for i,name in enumerate(joints):
        a=axes[name]
        pos[:,i]=pos[:,i-1]+R@xyz(a,'xyz')
        R=R@Rotation.from_euler('xyz',xyz(a,['roll','pitch','yaw'])).as_matrix()@Rotation.from_euler('z',q[:,i:i+1]).as_matrix()
        z[:,i]=R[:,:,2]
        J=np.array([np.cross(z,pos[:,i:i+1]-pos)]+[np.cross(z,R[:,None,:,j]) for j in range(3)])
        G[:,:,i*10:i*10+4]=9.81*J[:,:,:,2].transpose(1,2,0)
        for k,(j,l) in enumerate([(0,0),(0,1),(0,2),(0,3),(1,1),(2,2),(3,3),(1,2),(1,3),(2,3)]):
            B=J[j]@J[l].transpose(0,2,1)
            A[:,:,:,10*i+k]=B if j==l else B+B.transpose(0,2,1)
    return A.reshape(-1,70),G.reshape(-1,70)
def support(link):
    raw=(Path('sim/robosuite/robosuite/models/assets/robots/panda/meshes')/(link+'.stl')).read_bytes()
    pts=np.unique(np.array([r[:12] for r in struct.iter_unpack('<12fH',raw[84:])])[:,3:].reshape(-1,3),axis=0)
    return pts[ConvexHull(pts).vertices]
def cloud(v):
    # Positive quadrature restricted to the convex collision solid.
    dirs=np.array(np.meshgrid(*[[-1,0,1]]*3)).reshape(3,-1).T
    boundary=v[np.unique(np.argmax(v@dirs.T,axis=0))]
    return np.vstack([boundary,(boundary+v.mean(0))/2,v.mean(0)])
def score(y):
    return np.sqrt(np.mean(y*y))
def assess(reg,models):
    for name,b in models.items():
        print(name,'RMSE vs identification (M, G)',*[score(a@(b-models['Gaz'])) for a in reg],
              'relative',*[score(a@(b-models['Gaz']))/score(a@models['Gaz']) for a in reg])
def solve(reg, P, target, masses):
    # Relative Frobenius least squares for M and gravity, same weight.
    A=np.vstack([a/np.linalg.norm(a@target) for a in reg])
    B=A@P
    # Resolve unobserved directions with the minimum weight norm.
    H=B.T@B+1e-6*np.eye(P.shape[1])
    coefficients=quadprog.solve_qp(H,B.T@(A@target),np.c_[P[::10].T,np.eye(len(H))],
                                    np.r_[masses,np.zeros(len(H))],len(masses))[0]
    assert coefficients.min()>-1e-9
    return (P@coefficients).reshape(-1,10)
def robust_tensor(b, v):
    # Keep the fitted first moments. Find the closest inertia supported on the
    # same cloud satisfying the triangle inequalities for every +/-2% draw.
    m,c,I=unpack(b)
    points=cloud(v)
    T=np.stack([moments(1,p,np.zeros((3,3))) for p in points]).T
    r=points-c
    tensors=np.sum(r*r,axis=1)[:,None,None]*np.eye(3)-r[:,:,None]*r[:,None,:]
    M=tensors.reshape(len(r),9).T
    H=M.T@M+1e-14*np.eye(len(r))
    A=np.c_[T[:4].T,np.eye(len(r))]
    rhs=np.r_[b[:4],np.zeros(len(r))]
    for k in range(100):
        J=unpack(b)[2]
        e,Q=np.linalg.eigh(J)
        margin=.98*J.trace()-2*e[-1]
        if margin>1e-9: # reserve for the XML rounding of all six components
            if k:
                print('cuts',k,'inertia change (Frobenius)',np.linalg.norm(J-I),
                      'min weight',w.min(),'first moment error',abs(A[:,:4].T@w-rhs[:4]).max())
                assert w.min()>-1e-10 and np.allclose(A[:,:4].T@w,rhs[:4],atol=1e-12,rtol=0)
            return b
        # Add the violating direction as a linear constraint on point masses.
        q=Q[:,-1]
        A=np.c_[A,.98*tensors.trace(axis1=1,axis2=2)-2*(q@tensors@q)]
        rhs=np.r_[rhs,2e-9]
        w=quadprog.solve_qp(H,M.T@I.ravel(),A,rhs,4)[0]
        b=T@w
    raise ValueError('infeasible perturbation margin')
if __name__=='__main__':
    candidates={name:np.concatenate([beta(d[key]) for key in links]) for name,d in
                [('Gaz',fields('gaz')),('FR3',arm),('FER',fields('fer_arm'))]}
    meshes=[support(l) for l in links]
    for l,v,b in zip(links,meshes,candidates['FR3'].reshape(7,10)):
        m,c,I=unpack(b)
        print(l,'FR3 COM',c,'extents',v.min(0),v.max(0),'variance vs box',(.5*I.trace()-I.diagonal())/m,np.ptp(v,0)**2/4)
    P=block_diag(*[np.stack([moments(1,p,np.zeros((3,3))) for p in cloud(v)]).T for v in meshes])
    masses=candidates['FR3'][::10]
    bounds=np.array([xyz(limits[j],('lower','upper')) for j in joints])
    poses=lambda n,s:qmc.scale(qmc.Sobol(7,seed=s).random_base2(n),*bounds.T)
    train=matrix(poses(7,0))
    fit=solve(train,P,candidates['Gaz'],masses)
    candidates['nominal']=fit.ravel().copy()
    fit=np.stack([robust_tensor(b,v) for b,v in zip(fit,meshes)])
    candidates['fit']=fit.ravel()
    for name,b in zip(links,fit):
        m,c,I=unpack(b)
        e=np.linalg.eigvalsh(I)
        print(name,'mass',m,'c',c,'principal',e,'triangle margin',e.sum()-2*e.max(),'worst',.98*e.sum()-2*e.max())
        assert .98*e.sum()>2*e.max()
    print('held out')
    assess(matrix(poses(10,1)),candidates)
    ans={}
    for name,b in zip(links,fit):
        m,c,I=unpack(b)
        ans[name]=dict(mass=f'{m:.10f}',xyz=' '.join(f'{a:.10f}' for a in c),rpy='0 0 0',
                      **{x+y:f'{I[i,j]:.11f}' for i,x in enumerate('xyz') for j,y in enumerate('xyz') if i<=j})
    (here/'fit.json').write_text(json.dumps(ans,indent=1)+'\n')
