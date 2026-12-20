"""Summarize closed-loop refinements, with errors on a common 2 ms clock."""
import json,csv
from pathlib import Path
import numpy as np

E=Path(__file__).resolve().parent
R=E.parent/'runs'
rows=[]
for tag in ['old','compact','fit','distal','outer','ends','inner','panel','selected']:
    metrics={}
    for path in E.glob('probe-'+tag+'-*.jsonl'):
        for line in path.read_text().splitlines():
            v=json.loads(line)
            if v['seed']==0:
                metrics[v['n']]=v
    if not metrics:
        continue
    def grid(n):
        # Endpoints for configuration, 2ms means for force.
        a=np.load(R/f'{tag}-0-{n}.npy')
        return np.c_[a[n-1::n,:2],a[:,5].reshape(-1,n).mean(axis=1)]
    finest=grid(max(metrics))
    for n,v in sorted(metrics.items()):
        delta=grid(n)-finest
        c=v['clip']
        w=v['full']
        rows.append(dict(name=tag,dt_ms=v['step_ms'],success=v['success'],warnings=v['warnings'],
                         hinge=w['final'][0],latch=w['final'][1],hinge_max=w['hinge'][0],
                         alpha=w['alpha'][0],t_alpha=w['alpha'][1],omega=w['omega'][0],
                         one_normal=w['max_normal'][0],one_force=w['max_force'][0],
                         net=w['resultant'][0],total=w['sum_normal'][0],time=w['sum_normal'][1],
                         avg20=w['max20ms_N'],impulse=w['normal_impulse_Ns'],depth_mm=w['depth'][0]*1000,
                         clip_total=c['sum_normal'][0],clip_impulse=c['normal_impulse_Ns'],clip_alpha=c['alpha'][0],
                         clip_time=c['alpha'][1],clip_avg20=c['max20ms_N'],clip_depth_mm=c['depth'][0]*1000,
                         hinge_rms=np.mean(delta[:,0]**2)**.5,latch_rms=np.mean(delta[:,1]**2)**.5,
                         normal_mae=np.mean(abs(delta[:,2])),common_clock_force_max=grid(n)[:,2].max()))
with (E/'convergence.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
for row in rows:
    print(*[f'{x:.6g}' if isinstance(x,float) else x for x in row.values()])
