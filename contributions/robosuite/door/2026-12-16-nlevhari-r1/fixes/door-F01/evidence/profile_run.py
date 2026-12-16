"""Attribute simulation compute time. Use the PYTHONPATH of the corresponding export."""
import sys,cProfile,pstats,time,json
from pathlib import Path
sys.path.insert(0,str(Path('cases/door').resolve()))
import run
p=cProfile.Profile()
p.enable()
r=run.run_episode(0)
p.disable()
print(r,flush=True)
s=pstats.Stats(p).strip_dirs().sort_stats('cumulative')
s.print_stats(40)
s.sort_stats('time').print_stats(25)
