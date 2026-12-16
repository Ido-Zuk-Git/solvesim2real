"""Cross-check evidence artifacts for the completed branch without starting a simulation."""
import json,hashlib,subprocess,sys
from pathlib import Path
E=Path(__file__).resolve().parent
F=E.parent
R=F/'runs'
U=F.parent/'runs/upstream'
pin='5ce6643f3092639d08f7b0f90ed1c6a84f50552c'
def git(*a):return subprocess.check_output(['git','-C',U,*a])
def sha(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads(p.read_text())
patch=(F/'fix.diff').read_bytes()
assert git('merge-base',pin,'HEAD').strip().decode()==pin
assert git('diff',pin,'HEAD')==patch==(F/'current.diff').read_bytes()
assert not git('status','--porcelain')
for line in (E/'sources.txt').read_text().splitlines():
    name,h,url=line.split()
    assert sha((R/'sources'/(name+('.csv' if url.endswith('.csv') else ''))).read_bytes())==h
d=read(E/'metrics.json')
for k,s in d.items():
    assert s['ranges']['warning_count']==[0,0]
    assert s['max_ctrl_minus_force']==0 and not any(s['max_forward_error_passive_bias_actuator'])
    assert s['gravity_check']<5e-14
    if k.startswith('fixed') or k=='current':
        log=read(R/k/'run.json')
        assert (log['base_sha256'] if k=='current' else log['diff_sha256'])==sha(patch)
        assert s['peak_abs_U'][4]==12 and s['gt12_steps5']==0
        assert max(s['max_rate'])<1000
        assert all(body['inside'] and body['ratio']<.555 for body in s['geometry'].values())
        assert s['metrics']['physics_steps']==5000
        assert s['hash']==log['state_hash']
    print(k,s['hash'][:16], 'J5 at 1s',s['samples']['500']['u5'],'E change',s['samples']['575']['desired5']-s['samples']['574']['desired5'])
assert d['fixed0']['hash']==d['current']['hash']
assert d['fixed0']==d['current']
prior=read(R/'first/evidence/metrics.json')
assert all(d[k]==prior[k] for k in ('as_is','base1','base2'))
assert all(d[k]['hash']!=prior[k]['hash'] for k in ('fixed0','fixed1','fixed2'))
assert read(E/'ablate.json')['all']['state_hash']==d['fixed0']['hash']
assert read(E/'ablate.json')['original']['state_hash']==d['as_is']['hash']
edges=read(E/'transitions.json')['fixed0']
assert edges['inertia']['worst_possible']>0 and edges['inertia']['invalid']==0
for k in ('plain','resume','mass','mass_const','mass_live'):
    assert edges[k]['rate']<1000 and max(map(abs,edges[k]['start_e']))<1e-10
assert (E/'key.mp4').stat().st_size<3000000
if (E/'cost.json').exists():
    for label,arr in read(E/'cost.json').items():
        from statistics import median
        a,b=[[r['wall_s'] for r in arr[side]] for side in 'AB']
        assert len(a)==len(b)>=5 and median(b)<=1.05*median(a)
        assert all((a['state_hash']==b['state_hash'])==(label in ('other','sawyer')) for a,b in zip(arr['A'],arr['B']))
        for z in arr['B']:
            if label.startswith('Door'):assert z['diff_sha256']==sha(patch)
            else:assert z['export']==read(R/'fixed0/run.json')['export']
varied=read(E/'varied.json')
assert varied['state_hash']==read(E/'cost.json')['varied']['B'][0]['state_hash']
assert all(e<lim+1e-10 for e,lim in zip(varied['enabled_peak'],[87]*4+[12]*3))
assert varied['max_rate']<1000 and not varied['warnings'] and varied['hold_delta_u']==0
print('verified',git('rev-parse','HEAD').decode().strip(),sha(patch))
