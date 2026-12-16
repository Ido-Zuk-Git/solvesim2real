"""Check whether deleting any one pair could move the wall median above the limit."""
import json,statistics
from pathlib import Path
from sys import argv
from subprocess import run
E=Path(__file__).resolve().parent
R=E.parent/'runs/cost'
def change(pairs):
    a,b=zip(*pairs)
    return (statistics.median(b)/statistics.median(a)-1)*100
def samples(name):
    pairs=[]
    for p in sorted(R.glob(name+'_*A/run.json')):
        b=p.parent.with_name(p.parent.name[:-1]+'B')/'run.json'
        if b.exists():
            pairs.append([json.loads(x.read_text())['wall_s'] for x in (p,b)])
    return pairs
def check(k):
    v=samples(k)
    assert len(v)>=5
    loo=[change(v[:i]+v[i+1:]) for i in range(len(v))]
    print(f'{k:10} {len(v):2} pairs   full {change(v):+5.2f}%   drop one pair [{min(loo):+5.2f}, {max(loo):+5.2f}]%',flush=True)
    return max(change(v),max(loo))<5
labels='Door0 Door1 Door2 varied mobile pair bare hand other sawyer'.split()
if '--extend' in argv:
    for count in (9,15,23):
        add=[k for k in labels if not check(k) and len(samples(k))<count]
        if not add:break
        run(['python3','-B',E/'cost.py',str(count),*add],check=True)
for k in labels:
    check(k)
