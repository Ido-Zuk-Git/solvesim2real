"""Run one child at a time. Extend a group by raising the pair count."""
import json,subprocess,sys
from pathlib import Path
E=Path(__file__).resolve().parent
R=E.parent/'runs'/'cost'
F=E.parent
for label in sys.argv[2:]:
    for i in range(int(sys.argv[1])):
        for side in 'AB':
            out=R/f'{label}_{i:02d}{side}'
            out.mkdir(exist_ok=True,parents=True)
            record=out/'run.json'
            if record.exists():continue
            cmd=['python3','-B']
            if label.startswith('Door'):
                cmd+=['sim/tools/run.py','--seed',label[-1],'--out',str(out),'--base','pjl/cases/door-R01/base.diff','--no-log']
                if side=='B':cmd+=['--diff',str(F/'fix.diff')]
            else:
                cmd+=[str(E/'timed.py'),label,side,str(out)]
            with open(out/'process.log','w') as f:
                print(' '.join(cmd),file=f,flush=True)
                p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
            if p.returncode:
                print('ERROR',out,flush=True)
                break
            d=json.loads(record.read_text())
            print(out.name,d['wall_s'],d['peak_rss_mb'],d['state_hash'][:10],flush=True)
        else: continue
        break
