"""Fresh measurement parent per process, matching sim/tools/run.py."""
import os,sys,json,time,resource
from pathlib import Path
sys.path.insert(0,'sim/tools')
import execution
E=Path(__file__).resolve().parent
R=E.parent/'runs'
label,side,out=sys.argv[1:]
base=R/('fixed0' if side=='B' else 'trial0')/'run.json'
export=json.loads(base.read_text())['export']
env=dict(execution.environment(),PYTHONPATH=export,MUJOCO_GL='disabled',PYTHONHASHSEED='0',CAP='6G',MALLOC_ARENA_MAX='2')
with execution.take_slot('environment'):
    t=time.monotonic()
    p=execution.capped([str(Path('sim/env-5ce6643f3092/bin/python').absolute()),str(E/'spread.py'),label],
                        env=env,capture_output=True)
    dt=time.monotonic()-t
    rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024
print(p.stderr,p.stdout)
p.check_returncode()
result=json.loads(p.stdout.splitlines()[-1])
result.update(wall_s=round(dt,3),peak_rss_mb=round(rss,1),export=export,side=side)
Path(out,'run.json').write_text(json.dumps(result,indent=1)+'\n')
