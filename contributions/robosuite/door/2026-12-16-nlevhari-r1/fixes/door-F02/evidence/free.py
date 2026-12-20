"""Independent fixed-handle geometry check and identical hinge motion probe on exports."""
import sys,json,hashlib
from pathlib import Path
import mujoco as mj
import numpy as np
import robosuite
from layouts import verify

source=json.loads((Path(sys.argv[1])/'run.json').read_text())
assert Path(robosuite.__file__).is_relative_to(source['export'])
np.random.seed(0)
env=robosuite.make('Door',use_latch=False,robots='Panda',seed=0,has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m=env.sim.model._model
d=mj.MjData(m)
j=env.hinge_qpos_addr
assert m.nv==m.nq==j+1 and m.body('Door_latch').jntnum[0]==0
v={}
if source['diff']:
    v['layout']=verify(m,'unlocked')
for part in ['door','latch']:
    b=m.body('Door_'+part)
    r=np.empty(9)
    mj.mju_quat2Mat(r,b.iquat)
    moments=r.reshape(3,3)**2@b.inertia
    v[part]=dict(center=b.ipos,rms=np.sqrt((b.inertia.sum()/2-moments)/b.mass[0]+b.ipos**2),
                 air_box=np.sqrt(12*(b.inertia.sum()/2-b.inertia)/b.mass[0]))
v['inputs']={k:hashlib.sha256(getattr(m,k).tobytes()).hexdigest() for k in
    'body_mass body_pos body_quat jnt_range jnt_axis jnt_pos dof_damping dof_frictionloss geom_pos geom_quat geom_type geom_size geom_contype geom_conaffinity geom_friction geom_solref geom_solimp'.split()}
d.qpos[j]=.2
d.qvel[j]=1
mj.mj_forward(m,d)
M=np.empty((m.nv,m.nv))
mj.mj_fullM(m,M,d.qM)
v.update(hinge_inertia=M[j,j],hinge_angle=d.qpos[j],speed=d.qvel[j],fluid=d.qfrc_fluid[j],bias=d.qfrc_bias[j],
         passive=d.qfrc_passive[j],contacts=d.ncon)
m.opt.viscosity=m.opt.density=0
mj.mj_forward(m,d)
v['dry']=d.qfrc_passive[j]
assert abs(v['passive']-v['dry']-v['fluid'])<1e-12
env.close()
Path(sys.argv[2]).write_text(json.dumps(v,indent=2,default=lambda x:x.tolist())+'\n')
