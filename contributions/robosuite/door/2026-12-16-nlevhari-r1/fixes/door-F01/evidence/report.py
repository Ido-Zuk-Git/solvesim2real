"""Summarize every completed pair in execution order. Run after extending the cost sample."""
from pathlib import Path
from statistics import median
import json
E=Path(__file__).resolve().parent
R=E.parent/'runs'/'cost'
groups=sorted(set(p.name.split('_')[0] for p in R.iterdir()))
table=['| Task | Pairs | Wall s before | Wall s after | Δ wall | Peak MiB before | Peak MiB after | Δ peak |',
       '|---|---:|---|---|---:|---|---|---:|']
raw=[]; sides={}
def med(x):return f'{median(x):.3f} [{min(x):g}–{max(x):g}]'
def pct(x,y):return f'{100*(median(y)/median(x)-1):+.2f}%'
for g in groups:
    A=[];B=[]
    for f in sorted(R.glob(g+'_*A/run.json')):
        other=R/(f.parent.name[:-1]+'B')/'run.json'
        if not other.exists(): continue
        a,b=[json.loads(p.read_text()) for p in (f,other)]
        if g.startswith('Door'):
            assert a['matches_baseline']
            assert b['state_hash']==json.loads((R.parent/('fixed'+g[-1])/'run.json').read_text())['state_hash']
        else:
            assert a['action_digest']==b['action_digest']
        A.append(a);B.append(b)
    if not A:continue
    s,t,x,y=[[r[k] for r in arr] for k in ('wall_s','peak_rss_mb') for arr in (A,B)]
    print(g,len(s),med(s),med(t),pct(s,t),med(x),med(y),pct(x,y),len({r['state_hash'] for r in A}),len({r['state_hash'] for r in B}),a['state_hash']==b['state_hash'])
    sides[g]={'A':A,'B':B}
    table.append(f'| {g} | {len(s)} | {med(s)} | {med(t)} | {pct(s,t)} | {med(x)} | {med(y)} | {pct(x,y)} |')
    raw.append(g+'  '+' '.join(f'{sa:g}/{ma:g}→{sb:g}/{mb:g}' for sa,sb,ma,mb in zip(s,t,x,y)))
(E/'cost.json').write_text(json.dumps(sides,indent=1)+'\n')
A=sum([sides[f'Door{k}']['A'] for k in range(3)],[])
B=sum([sides[f'Door{k}']['B'] for k in range(3)],[])
s,t,x,y=[[r[k] for r in arr] for k in ('wall_s','peak_rss_mb') for arr in (A,B)]
print('Door pooled',len(s),med(s),med(t),pct(s,t),med(x),med(y),pct(x,y))
print('Door median paired percentage',100*median(b/a-1 for a,b in zip(s,t)))
table.insert(2,f'| Door pooled | {len(s)} | {med(s)} | {med(t)} | {pct(s,t)} | {med(x)} | {med(y)} | {pct(x,y)} |')
(E/'cost.md').write_text('\n'.join(table)+'\n\nEach pair gives wall seconds / peak MiB before → after, in run order.\n\n```text\n'+'\n'.join(raw)+'\n```\n')
summary=['| Configuration | Side | Integration hash prefix | Contacts max | Max abs velocity | Tip kg each | Arm peak J5 | Peak rate | Near limit count | Peak air J5 |',
          '|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
for g,reps in sides.items():
    if g.startswith('Door'):continue
    for side in 'AB':
        rr=reps[side]
        assert len({r['state_hash'] for r in rr})==1
        assert all(r['steps']==1600 and not r['warnings'] for r in rr)
        a=rr[0]
        assert a['reward']==0
        pads=', '.join(map(str,sorted(set(a['pads'])))) or '–'
        def vals(f):
            return ', '.join(f'{f(arm):.6g}' for arm in a['arms']) or '–'
        for arm in a['arms']:
            if side=='B':
                assert arm['rate'] < 1000 and arm['first']<1e-10 and arm['active']>0 and arm['u5over']==0
                assert all(u<=lim for u,lim in zip(arm['peak'],[87]*4+[12]*3))
                # For the run with a disabled interval, varied.py separately audits the enabled steps.
                if g!='varied':
                    assert all(e<lim+1e-10 for e,lim in zip(arm['E'],[87]*4+[12]*3))
        summary.append(f"| {g} | {side} | {a['state_hash'][:16]} | {a['max_contacts']} | {a['peak_speed']:.4g} | {pads} | {vals(lambda x:x['peak'][4])} | {vals(lambda x:x['rate'])} | {vals(lambda x:x['active'])} | {vals(lambda x:x['air5'])} |")
(E/'spread.md').write_text('\n'.join(summary)+'\n')
