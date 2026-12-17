import time,sys,json,resource,hashlib
t=time.perf_counter()
folder,name,robot=sys.argv[1:]
sys.path.insert(0,json.load(open(folder+'/run.json'))['export'])
import numpy as np, robosuite, random, mujoco
random.seed(552)
np.random.seed(552)
env=robosuite.make(name,robots=robot,seed=552,has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m,d=env.sim.model._model,env.sim.data._data
spec=mujoco.mjtState.mjSTATE_INTEGRATION
state=np.empty(mujoco.mj_stateSize(m,spec))
digest=hashlib.sha256()
def record():
    mujoco.mj_getState(m,d,state,spec)
    assert np.isfinite(state).all()
    digest.update(state.tobytes())
record()
step=env.sim.step2
def capture():
    step()
    record()
env.sim.step2=capture
depth=0
if name.startswith('PickPlace'):
    ids={env.obj_body_id[o.name] for o in env.objects}
    depth=-1000*min([0.]+[c.dist for c in d.contact if set(m.geom_bodyid[c.geom])<=ids])
for _ in range(8): env.step(np.zeros(env.action_dim))
warnings=sum(int(w.number) for w in d.warning)
env.close()
print(json.dumps(dict(wall_s=round(time.perf_counter()-t,4),peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,2),state_hash=digest.hexdigest(),warnings=warnings,interobject_mm=depth)))
