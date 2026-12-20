"""Retain every run. Also resample whole pairs within each seed, so each sample has the same seed mix."""
from pathlib import Path
from statistics import median
import json,random
E=Path(__file__).resolve().parent
R=E.parent/'runs'/'cost'
rows={}
for group in sorted(R.iterdir()):
    pairs=[]
    for p in sorted(group.iterdir(),key=lambda p:int(p.name)):
        paths=[p/s/'run.json' for s in ['base','fixed']]
        if not all(f.exists() for f in paths):
            continue
        pair=[json.loads(f.read_text()) for f in paths]
        pairs.append(pair)
    if pairs:
        rows[group.name]=pairs

def md(x):
    return f'{x:.5g}'

def pct(a,b):
    return (b/a-1)*100

def stats(pairs,k):
    a,b=zip(*[(x[k],y[k]) for x,y in pairs])
    def line(seq):
        return f'{md(median(seq))} [{md(min(seq))}, {md(max(seq))}]'
    return f'{line(a)} | {line(b)} | {pct(median(a),median(b)):+.2f}%'

def uncertainty(groups):
    rand=random.Random(17)
    samples=[]
    for _ in range(5000):
        draw=[p for g in groups for p in rand.choices(g,k=len(g))]
        a,b=zip(*[(x['wall_s'],y['wall_s']) for x,y in draw])
        samples.append(pct(median(a),median(b)))
    samples.sort()
    return f'{samples[4749]:+.2f}%'

base=rows.copy()
seeds=[rows[k] for k in rows if k.startswith('seed')]
if seeds:
    rows['Door (all)']=[p for g in seeds for p in g]
lines=['| Environment | Pairs | Before s | After s | Δ | p95 Δ | Before MiB | After MiB | Δ |',
       '|---|---:|---|---|---:|---:|---|---|---:|']
values=['| Run | Wall seconds before / after | Peak MiB before / after |','|---|---|---|']
for name,ps in rows.items():
    if name!='Door (all)':
        for i,(a,b) in enumerate(ps):
            values.append(f'| {name} {i} | {a["wall_s"]} / {b["wall_s"]} | {a["peak_rss_mb"]} / {b["peak_rss_mb"]} |')
    lines.append(f'| {name} | {len(ps)} | {stats(ps,"wall_s")} | {uncertainty(seeds if name=="Door (all)" else [ps])} | {stats(ps,"peak_rss_mb")} |')
print('\n'.join(lines))
(E/'cost.md').write_text('\n'.join(lines+['']+values)+'\n')
summary={}
for name,ps in base.items():
    c=name.startswith('seed')
    key='state_hash' if c else 'hash'
    for side in [0,1]:
        assert len(set(pair[side][key] for pair in ps))==1, (name,side)
    a,b=ps[0]
    if not c:
        assert a['action_digest']==b['action_digest']
    if name.startswith(('Stack','Lift')):
        assert a[key]==b[key]
    summary[name]=[{k:v for k,v in r.items() if k not in ['wall_s','peak_rss_mb']} for r in (a,b)]
(E/'spread.json').write_text(json.dumps(summary,indent=2)+'\n')
