from pathlib import Path
import sys,json,itertools
import numpy as np
from scipy.spatial import ConvexHull
from scipy.optimize import linprog
sys.path.insert(0,'sim/tools/lib')
from rlr_log import Log
sys.stdout=open(sys.argv[-1],'w')
for folder in sys.argv[1:-1]:
 l=Log(folder); m=l.model()
 print(folder,json.load(open(Path(folder)/'run.json'))['scene_metrics'])
 p=l.body_xpos[0,:4]*1000
 print('reset mm',p,'final',1000*l.body_xpos[-1,:4],'peak drift',1000*np.linalg.norm(l.body_xpos[:,:4]-l.body_xpos[0,:4],axis=-1).max(0))
 H=[]
 for j,name in enumerate(l.names['key_bodies'][:4]):
  k,=np.where(m.geom_bodyid[l.key_geom_ids]==m.body(name).id)[0]
  g=l.key_geom_ids[k]; i=m.geom_dataid[g]; a=m.mesh_vertadr[i]
  v=m.mesh_vert[a:a+m.mesh_vertnum[i]].astype(float)
  w=1000*(v@l.geom_xmat[0,k].reshape(3,3).T+l.geom_xpos[0,k])
  print(name,'max radius',np.linalg.norm((w-p[j])[:,:2],axis=1).max(),'height range',w[:,2].min(),w[:,2].max())
  H.append(ConvexHull(w).equations)
  if j==2:
   print('corners',w[ConvexHull(w[:,:2]).vertices,:2])
 for a,b in itertools.combinations(range(4),2):
  h=np.vstack([H[a],H[b]])
  result=linprog([0,0,0,-1],A_ub=np.c_[h[:,:3],np.ones(len(h))],b_ub=-h[:,3],bounds=(None,None))
  assert result.success
  print(a,b,'center distance',np.linalg.norm((p[a]-p[b])[:2]),'common ball center and signed clearance',result.x)
 for r in range(l.ncon[0]):
  print([m.body(m.geom_bodyid[g]).name for g in [l.contact_geom1[r],l.contact_geom2[r]]],l.contact_dist[r]*1000)
 if folder==sys.argv[1]:
  from scipy.spatial import HalfspaceIntersection
  q=np.array([19.09459909,-385.53042447,829.20270425])
  for j in [2,3]:
   h=H[j]
   print('witness',q,'min inward clearance',-(h[:,:3]@q+h[:,3]).max(),'planar distance',np.linalg.norm(q[:2]-p[j,:2]))
   lines=np.c_[h[:,:2],h[:,2]*q[2]+h[:,3]]
   lines=lines[np.linalg.norm(lines[:,:2],axis=1)>1e-8]
   v=HalfspaceIntersection(lines,q[:2]).intersections
   print('section', ' '.join('%.2f,%.2f'%(60+x*2.5,-770-y*2.5) for x,y in v[ConvexHull(v).vertices]))
