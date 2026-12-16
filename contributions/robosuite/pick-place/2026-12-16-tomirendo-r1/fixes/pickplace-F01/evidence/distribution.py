import json,sys,time
sys.path[:0]=[json.load(open(sys.argv[1]+'/run.json'))['export'],'cases/pickplace']
from run import make,np
from robosuite.models.objects import BottleObject,LemonObject
from robosuite.utils.placement_samplers import UniformRandomSampler
env=make(552)
for s in [env.placement_initializer.samplers['CollisionObjectSampler'],UniformRandomSampler(name='fruit',mujoco_objects=[BottleObject('Bottle'),LemonObject('Lemon')],x_range=[-.1,.1],y_range=[-.1,.1])]:
    print(sys.argv[1],s.name)
    for obj in s.mujoco_objects:print(obj.name,obj.horizontal_radius,obj.get_bounding_box_half_size())
    orig=s._sample_x
    calls=[]
    def draw(r):
        calls.append(r)
        return orig(r)
    s._sample_x=draw
    s.rng=np.random.default_rng(0)
    xy=[]
    proposals=[]
    for i in range(10000):
        j=len(calls)
        pos=s.sample()
        proposals.append(len(calls)-j)
        xy.append([v[0][:2] for v in pos.values()])
    print('total proposals',sum(proposals),'max',max(proposals),'xy std mm',np.std(np.array(xy)*1000,axis=0))
env.close()
