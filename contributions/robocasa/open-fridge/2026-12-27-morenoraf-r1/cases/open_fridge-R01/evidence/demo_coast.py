"""demo_coast.py OUT CHECK_ASIS.jsonl: in the PUBLISHED human recordings (no scene controller), the longest stretch in which the door moves as a free door (only its own hinge friction, damping and spring act: I a = -(1 + v + 0.05 q))."""
import json,sys,numpy as np
S=json.load(open('cases/open_fridge/seeds.json'))['single_door']; out=[]
for l in open(sys.argv[2]):
    r=json.loads(l); s=r['seed']; d=S[s]['demo']; z=np.load(f'cases/open_fridge/inputs/demo_{d:03d}.npz'); i=json.load(open(f'cases/open_fridge/inputs/demo_{d:03d}.json')); j=[k for k,n in enumerate(i['doors']) if 'drawer' not in n][0]
    q=z['door'][:,j]; v=np.gradient(q,.05); I=r['I_hinge']; best=(0,0,0)
    for a in range(len(q)-10):                      # simulate a free door from each instant, count how long the recording follows it within 0.01 rad
        if q[a]<.15 or v[a]<.05: continue
        x,w=q[a],(q[a+1]-q[a-1])/.1; n=0
        for k in range(a+1,len(q)):
            for _ in range(10): w-=.005*(1+w+.05*x)/I; x+=.005*w
            if w<=0 or abs(x-q[k])>.01 or q[k]>1.55: break
            n=k-a
        if n>best[0]: best=(n,a,a+n)
    n,a,b=best; out.append(f"seed {s} demo {d}: free coast {n*.05:.2f} s, door {q[a]:.2f} -> {q[b]:.2f} rad, from t = {a*.05:.2f} s")
open(sys.argv[1],'w').write('\n'.join(out)+'\n'); print('\n'.join(out))
