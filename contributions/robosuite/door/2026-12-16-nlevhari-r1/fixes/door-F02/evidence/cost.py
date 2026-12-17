"""Alternate baseline then patched. $RUN owns the scene slot. Each other measurement uses a fresh timed process."""
from pathlib import Path
import json, sys, os, time, subprocess
sys.path.insert(0,'sim/tools')
import execution

F=Path('pjl/fixes/door-F02')
R=F/'runs'
E=F/'evidence'
C=Path('pjl/cases/door-R02')
PY=subprocess.check_output(['python3','-B','sim/tools/run.py','--python'],text=True).strip()
def one(case,idx,side):
    folder=R/'cost'/case/str(idx)/side
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/'run.json'
    if out.exists():
        return json.loads(out.read_text())
    fixed=side=='fixed'
    if case.startswith('seed'):
        cmd=['python3','-B','sim/tools/run.py','--seed',case[4:],'--no-log','--base',C/'base.diff','--out',folder]
        if fixed:
            cmd+=['--diff',F/'fix.diff']
        with (folder/'process.log').open('w') as log:
            subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
        d=json.loads(out.read_text())
        assert d['scene_metrics']['success'] and d['matches_baseline']!=fixed
        return d
    run=R/('fixed0' if fixed else 'base0')
    env=dict(execution.environment(),PYTHONPATH=json.loads((run/'run.json').read_text())['export'],
             MUJOCO_GL='disabled',PYTHONHASHSEED='0')
    with execution.take_slot('benchmark'):
        start=time.monotonic()
        result=execution.capped([PY,'-B',str(E/('iiwa.py' if case=='Locked-IIWA' else 'spread.py')),str(run),case],env=env,capture_output=True)
        elapsed=time.monotonic()-start
    (folder/'process.log').write_text(result.stderr+result.stdout)
    if result.returncode:
        raise RuntimeError(result.stderr)
    d=json.loads(result.stdout.splitlines()[-1])
    # Each timing driver has only its tiny --python lookup and one capped simulation child.
    import resource
    d.update(wall_s=round(elapsed,4),peak_rss_mb=round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024,1))
    out.write_text(json.dumps(d,indent=2)+'\n')
    return d

if __name__=='__main__':
    if sys.argv[1]=='one':
        data=one(*sys.argv[2:])
        print(*sys.argv[2:],data['wall_s'],data['peak_rss_mb'],flush=True)
    else:
        for idx in range(int(sys.argv[1])):
            for case in sys.argv[2:] or ['seed0','seed1','seed2','Unlocked-Panda','Locked-Sawyer','Release-Panda','Locked-IIWA','Lift-Panda','Stack-Sawyer']:
                for side in ['base','fixed']:
                    subprocess.run(['python3','-B',__file__,'one',case,str(idx),side],check=True)
