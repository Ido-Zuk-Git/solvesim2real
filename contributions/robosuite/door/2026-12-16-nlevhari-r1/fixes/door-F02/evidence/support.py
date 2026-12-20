"""Check the entire stock inertia and mass box, then release and pull a door at rest."""
import json, sys, itertools
from pathlib import Path
import numpy as np
import mujoco as mj
import robosuite
from robosuite.models.objects import DoorObject

src=json.loads((Path(sys.argv[1])/'run.json').read_text())
assert Path(robosuite.__file__).is_relative_to(src['export'])
fixed=bool(src['diff'])
def corners(model,obj):
    for name in (obj.door_body,obj.latch_body):
        b=model.body(name)
        r=np.empty(9)
        mj.mju_quat2Mat(r,b.iquat)
        R=r.reshape(3,3)
        pv=[]
        vv=[]
        for *i,scale in itertools.product((.98,1.02),repeat=4):
            J=b.inertia*i
            v=(J.sum()/2-J)/(b.mass[0]*scale)
            pv.append(v)
            vv.append((R**2)@v)
        lo=np.min(vv,axis=0)
        hi=np.max(vv,axis=0)
        print(name,"principal_var_min",np.min(pv),"axis_variance_range",lo,hi,
              "max_second",hi+b.ipos**2)
        if fixed:
            assert np.min(pv)>0
            if name==obj.door_body:
                assert np.allclose(abs(R).max(axis=0),1) and np.allclose(abs(R),abs(R).round(),atol=1e-12)
                # For all corners and the intervening continuum, choose two y layers with
                # uniform half-width .5 mm each. The two center offsets multiply to
                # the desired variance minus the layers' own contribution.
                half=.0005
                c=b.ipos[1]
                left=.02-half+c
                right=.02-half-c
                scale=np.sqrt((np.array([lo[1],hi[1]])-half*half/3)/(left*right))
                assert 0<scale[0]<=scale[1]<1
                assert scale[0]*(left+right)>2*half
                hx,_,hz=np.sqrt(3*hi)
                x=b.ipos[0]
                assert abs(x)+hx<.22 and hz<.29
                gap=x-hx-model.body(obj.latch_body).pos[0]-.025
                assert gap>0
                print("RMS_y_mm",np.sqrt(np.array([lo[1],hi[1]])+c*c)*1000,
                      "layer_scales",scale,"min_internal_gap_mm",(scale[0]*(left+right)-2*half)*1000,
                      "max_hx_hz_mm",hx*1000,hz*1000,"min_shaft_gap_mm",gap*1000)
for lock in (False,True):
    door=DoorObject(name="Cabinet",lock=lock,damping=.1,friction=0.)
    model=door.get_model()
    print("lock",lock)
    corners(model,door)
    if not lock: continue
    # Use the actual task for its radian joint ranges and placement.
    np.random.seed(0)
    env=robosuite.make('Door',robots='Panda',seed=0,use_latch=True,has_renderer=False,
                       has_offscreen_renderer=False,use_camera_obs=False)
    env.reset()
    m,d=env.sim.model._model,env.sim.data._data
    q0=d.qpos.copy()
    print("hinge friction, damping",m.dof_frictionloss[-2],m.dof_damping[-2],"latch gravity at reset",-d.qfrc_bias[-1])
    for n in (1,8):
        mj.mj_resetData(m,d)
        d.qpos[:]=q0
        m.opt.timestep=.002/n
        pairs=set()
        trace=[]
        for i in range(3000*n):
            if i>=2500*n:
                d.qfrc_applied[-2]=1.
            mj.mj_step(m,d)
            trace.append([*d.qpos[-2:],d.qvel[-1]])
            for c in d.contact:
                pair=tuple(sorted([m.geom(g).name for g in c.geom]))
                if any('Cabinet' in x or 'Door' in x for x in pair):
                    pairs.add(pair)
        a=np.array(trace)
        assert np.isfinite(a).all()
        print("step_ms",2/n,"rest_5s",a[2500*n-1],"max_abs_rest_hinge",abs(a[:2500*n,0]).max(),
              "after_1Nm_for_1s",a[-1],"max_hinge",a[:,0].max(),"contacts",sorted(pairs),"warnings",sum(d.warning.number))
    env.close()
