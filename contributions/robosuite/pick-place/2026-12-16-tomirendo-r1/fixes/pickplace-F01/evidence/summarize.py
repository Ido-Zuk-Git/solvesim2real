import json,csv,statistics as stats,sys
from pathlib import Path
r=Path('pjl/fixes/pickplace-F01/runs')
e=r.parent/'evidence'
def read(path):return json.loads(path.read_text())
with (e/'measurements.csv').open('w') as out:
    w=csv.writer(out)
    w.writerow(['environment','repeat','seed','side','wall_s','peak_rss_mb','state_hash','warnings','interobject_mm','initial_depth_mm','peak_speed_m_s','settled_speed_m_s','max_displacement_mm','task_success'])
    for name in ['scene','PickPlace-Sawyer','PickPlaceCan-Panda','Lift-Panda']:
        a,b=[],[]
        for i in range(1,100):
            paths=[[r/f'{side}-{i}-{seed}/run.json' if name=='scene' else r/f'{name}-{i}-{side}.json' for side in 'bf'] for seed in ([0,1,2,3,552,4,5,6,7,8] if name=='scene' else [552])]
            if not all(p.exists() and p.stat().st_size for pair in paths for p in pair):break
            for pair in paths:
                for p,side,rows in zip(pair,'bf',[a,b]):
                    row=read(p)
                    row.update(row.get('scene_metrics',{}))
                    rows.append(row)
                    w.writerow([name,i,row.get('seed',552),side]+[row.get(k) for k in 'wall_s peak_rss_mb state_hash warnings interobject_mm initial_depth_mm peak_speed_m_s settled_speed_m_s max_displacement_mm task_success'.split()])
        if not a:continue
        print(name,len(a),'matches',sum(x['state_hash']==y['state_hash'] for x,y in zip(a,b)))
        for key in ['wall_s','peak_rss_mb']:
            x,y=([row[key] for row in rows] for rows in [a,b])
            print(key,*(f'{stats.median(z):.4f} [{min(z)}, {max(z)}]' for z in (x,y)),round(100*(stats.median(y)/stats.median(x)-1),3))
        for rows in a,b:
            print('maxima',[(k,max(row[k] for row in rows)) for k in 'warnings interobject_mm initial_depth_mm peak_speed_m_s settled_speed_m_s max_displacement_mm task_success'.split() if k in rows[0]])
