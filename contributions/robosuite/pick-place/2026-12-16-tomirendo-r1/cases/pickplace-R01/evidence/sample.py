import json,sys
sys.path[:0]=[json.load(open(sys.argv[1]+'/run.json'))['export'],'cases/pickplace']
from run import make,np
env=make(552)
s=env.placement_initializer.samplers['CollisionObjectSampler']
draw=s._sample_x
calls=[]
def count(r):
 calls.append(r)
 return draw(r)
s._sample_x=count
s.rng=np.random.default_rng(0)
for _ in range(1000): s.sample()
with open(sys.argv[2],'w') as f:
 print('1000 draws, proposals',len(calls),'rejected',len(calls)-4000,file=f)
 for o in s.mujoco_objects: print(o.name,o.horizontal_radius,o.bottom_offset,o.top_offset,file=f)
env.close()
