from pathlib import Path
import json
E=Path(__file__).resolve().parent
R=E.parent/'runs'
data={}
for src in ('first/fixed0','fixed0'):
    def read(key):
        return json.loads((R/src/(key+'.log')).read_text().splitlines()[-1])
    r=data[src]={k:read(k) for k in ('plain','resume','mass','mass_const','mass_live','inertia')}
    print(src,r['inertia'])
    assert r['mass']['body_mass']==r['mass_const']['body_mass']!=r['plain']['body_mass']
    assert len({t['actions'] for t in r.values() if 'actions' in t})==1
    for k,v in r.items():
        if k=='inertia':continue
        first=max(map(abs,v['start_e']))
        print(k,'start',first,'max rate',v['rate'],'violations',v['over_limit'],'warnings',v['warnings'],
              'old projection error',v['projection_error'],'live error',v['gravity_sum_error'])
        if k=='resume':
            print('restart',v['restart'],'delta E',v['jump'],'max rate at restart',v['resume_rate'])
        if src=='fixed0':
            assert first<1e-10 and v['rate']<1000 and not v['over_limit'] and not v['warnings']
            assert v['gravity_sum_error']<1e-10
    if src=='fixed0':
        assert not r['inertia']['invalid'] and r['inertia']['worst_possible']>0
    else:
        assert r['inertia']['invalid']==47 and r['mass']['over_limit']==70 and r['resume']['over_limit']==7
(E/'transitions.json').write_text(json.dumps(data,indent=1)+'\n')
