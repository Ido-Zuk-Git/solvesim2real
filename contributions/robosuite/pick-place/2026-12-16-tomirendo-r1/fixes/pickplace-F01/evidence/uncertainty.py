import csv,statistics,random
from pathlib import Path
rng=random.Random(552)
med=statistics.median
rows=list(csv.DictReader((Path(__file__).parent/'measurements.csv').open()))
for env in sorted({row['environment'] for row in rows}):
    for key in ('wall_s','peak_rss_mb'):
        a,b=([float(row[key]) for row in rows if row['environment']==env and row['side']==side] for side in 'bf')
        pairs=list(zip(a,b))
        deltas=[]
        for _ in range(10000):
            x,y=zip(*rng.choices(pairs,k=len(pairs)))
            deltas.append(100*(med(y)/med(x)-1))
        deltas.sort()
        print(env,key,'paired bootstrap middle 95% of median deltas',round(deltas[250],3),round(deltas[9749],3))
