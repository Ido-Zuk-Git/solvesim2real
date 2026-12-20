"""Uniform box integrals for the two assets and the counterfactuals, SI except input box coordinates (mm).
No hardware data. Preserve the specified masses, and preserve centroids if feasible.
"""
from math import sqrt, prod
from itertools import combinations, product
from pathlib import Path
import json

# x,y,z center followed by half-sizes
lever = [85,-100,0,60,14,19]
cases = {
    'compact': ([82,65,14,255], [[56,-100,0,30,14,19],[-38,50,0,16,11,16],[0,-20,0,17,58,17]]),
    'fit': ([sqrt((190**2-70**2)/3),70,18,285], [lever,[-55,50,0,23,11,16],[0,0,0,17,60,17]]),
    'distal': ([118,57,18,285], [[110,-100,0,35,14,19],[-65,50,0,15,11,16],[0,10,0,17,50,17]]),
}
cases['ends']=(cases['fit'][0],[[130,-100,0,17,14,19],[-72,50,0,10,11,14],[0,30,0,17,30,17]])
cases['outer']=(cases['fit'][0],cases['distal'][1])
cases['inner']=(cases['fit'][0],cases['compact'][1])
cases['panel']=(cases['compact'][0],cases['fit'][1])
cases['unlocked'] = (cases['fit'][0], [lever,[0,-62.5,0,17,60,17]])
cases['weighted']=(cases['fit'][0], [[120,-100,0,29,14,19],[-44,50,0,16,11,22],[0,-30,0,17,65,17]])
ij = [(0,0),(1,1),(2,2),(0,1),(0,2),(1,2)]

def props(boxes, mass, frac):
    assert min(frac)>0 and abs(sum(frac)-1)<1e-14
    c = [sum(f*b[i] for b,f in zip(boxes,frac)) for i in range(3)]
    def cov(i,j):
        return 1e-6*sum(f*((b[i]-c[i])*(b[j]-c[j]) + (i==j)*b[i+3]**2/3) for b,f in zip(boxes,frac))
    trace = sum(cov(i,i) for i in range(3))
    tensor = [mass*((i==j)*trace - cov(i,j)) for i,j in ij]
    return dict(mass=mass, center=[x*.001 for x in c], tensor=tensor, boxes_mm=boxes, fractions=frac,
                densities=[mass*f/(8e-9*prod(b[3:])) for f,b in zip(frac,boxes)],
                J_y=tensor[1]+mass*1e-6*(c[0]**2+c[2]**2), rms_y=sqrt(cov(1,1)+1e-6*c[1]**2))

def layout(name):
    (d,w,t,h), boxes=cases[name]
    panel=props([[29.6816+s*d,-1.52345,0,w,t,h] for s in (-1,1)],2.43455,[.5,.5])
    if name in ('unlocked','weighted'):
        panel=props([[29.6816,-1.52345+s*13.5,0,110,4.5,115] for s in (-1,1)],2.43455,[.5,.5])
    if name=='weighted':
        weights=[.85,.05,.10]
    elif name=='unlocked':
        vol=[prod(b[3:]) for b in boxes]
        weights=[v/sum(vol) for v in vol]
    else:
        a,b,y=boxes[0][0],boxes[1][0],boxes[2][1]
        p=(-17.762*(50-y)-b*(13.8544-y))/(a*(50-y)-b*(-100-y))
        q=(-17.762-a*p)/b
        weights=[p,q,1-p-q]
    handle=props(boxes,.1,weights)
    return {'door':panel,'latch':handle}

def verify(model,name):
    """Inspect actual compiled boxes/cylinders, including the small quaternion tilts."""
    import numpy as np
    import mujoco as mj
    def rotation(q):
        out=np.empty(9)
        mj.mju_quat2Mat(out,q)
        return out.reshape(3,3)
    def margin(b,part):
        g=model.geom('Door_'+part)
        points=np.array(b[:3])+np.array(list(product([-1,1],repeat=3)))*b[3:]
        u=(points*.001-g.pos)@rotation(g.quat)
        if g.type[0]==mj.mjtGeom.mjGEOM_BOX:
            return (g.size-abs(u)).min()
        assert g.type[0]==mj.mjtGeom.mjGEOM_CYLINDER
        return min(g.size[0]-np.linalg.norm(u[:,:2],axis=1).max(),g.size[1]-abs(u[:,2]).max())
    spec=layout(name)
    for key,data in spec.items():
        body=model.body('Door_'+key)
        r=rotation(body.iquat)
        tensor=(r*body.inertia)@r.T
        assert min(body.inertia)>0 and 2*max(body.inertia)<sum(body.inertia)
        assert abs(body.mass[0]-data['mass'])<1e-12
        assert np.max(abs(body.ipos-data['center']))<1e-12
        data['tensor_error']=max(abs(tensor[i,j]-x) for (i,j),x in zip(ij,data['tensor']))
        assert data['tensor_error']<1e-10
        data['air_box_m']=np.sqrt(12*(sum(body.inertia)/2-body.inertia)/data['mass']).tolist()
        boxes=data['boxes_mm']
        # Corners suffice by convexity. Split the nominal tip in two convex pieces.
        if key=='door':
            margins=[margin(b,'panel') for b in boxes]
        else:
            margins=[margin(boxes[0],'handle'),margin(boxes[-1],'handle_base')]
            if name in ('fit','panel'):
                x,y,z,a,b,c=boxes[1]
                margins.extend([margin([x+s*a/2,y,z,a/2,b,c],g) for s,g in ((-1,'latch_tip'),(1,'latch'))])
            elif name!='unlocked':
                margins.append(margin(boxes[1],'latch' if name in ('compact','inner','weighted') else 'latch_tip'))
        data['margins_mm']=[1000*x for x in margins]
        assert min(margins)>0
        data['pair_gaps_mm']=[max(abs(a[i]-b[i])-a[i+3]-b[i+3] for i in range(3)) for a,b in combinations(boxes,2)]
        assert min(data['pair_gaps_mm'])>0
    origin=model.body('Door_latch')
    assert np.allclose(origin.quat,[1,0,0,0])
    if name!='unlocked':
        j=model.joint('Door_latch_joint')
        assert np.array_equal(j.axis,[0,1,0]) and not j.pos.any()
    else:
        assert not origin.jntnum[0]
    ox,oy,_=origin.pos*1000
    shaft=model.geom('Door_handle_base')
    assert np.allclose(shaft.pos[[0,2]],0) and np.isclose(abs(rotation(shaft.quat)[1,2]),1)
    # Full cylinder invariant under rotation, other blocks preserve y. Hinge moves both together.
    gaps=[]
    for x,y,z,a,b,c in spec['door']['boxes_mm']:
        gaps.append(x-a-ox-1000*shaft.size[0])
        gaps.extend(abs(y-oy-l[1])-b-l[4] for l in spec['latch']['boxes_mm'][:-1])
    assert min(gaps)>0
    spec['cross_body_gaps_mm']=gaps
    return spec

if __name__=='__main__':
    for name in cases:
        for k,b in layout(name).items():
            print(name,k,' '.join(f'{x:.15g}' for x in b['center']+b['tensor']),b['fractions'],b['J_y'],b['densities'])
