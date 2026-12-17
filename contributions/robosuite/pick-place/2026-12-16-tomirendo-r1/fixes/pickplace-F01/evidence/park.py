import sys,json
sys.path.insert(0,json.load(open(sys.argv[1]+'/run.json'))['export'])
import robosuite
env=robosuite.make('PickPlaceCan',robots='Panda',seed=552,has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False)
env.reset()
m,d=env.sim.model._model,env.sim.data._data
ids={env.obj_body_id[o.name]:o.name for o in env.objects}
for i,name in ids.items():print(name,d.xpos[i])
for c in d.contact:
    a,b=m.geom_bodyid[c.geom]
    if a in ids and b in ids:print(ids[a],ids[b],1000*c.dist)
env.close()
