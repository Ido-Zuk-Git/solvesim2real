"""Use PJL's documented non-systemd mode with a process RSS guard for sparse MuJoCo arenas."""
import sys,os,subprocess,resource,signal
from pathlib import Path
sys.path.insert(0,'sim/tools')
import execution
if __name__=='__main__':
    if len(sys.argv)>1:
        src=Path(sys.argv[1]).absolute()
        target=os.environ.get('TEST_PATH',str(src))
        run=Path(__file__).resolve().parent.parent/'runs'
        env=dict(execution.environment(), HOME=str(run/'tmp'), PYTHONHASHSEED='0',
                 PYTHONPATH=str(src)+os.pathsep+str(Path('pjl/fixes/door-F01/runs/deps').absolute()),MUJOCO_GL='egl',PYOPENGL_PLATFORM='egl',
                 NUMBA_DISABLE_JIT='1',PYNPUT_BACKEND='dummy',MALLOC_ARENA_MAX='2',
                 MALLOC_TRIM_THRESHOLD_='131072',PYTEST_ADDOPTS=f"-p no:cacheprovider -v --tb=short {target} "+' '.join(sys.argv[2:]),
                 PJL_CAP_MODE='none',CAP='6G')
        with execution.take_slot('pytest'):
            rc=subprocess.run([str(execution.common.CAPPED),'sim/env-5ce6643f3092/bin/python','-B',__file__],env=env)
        print('peak RSS MiB',resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024,flush=True)
        print('pytest return code',rc.returncode,flush=True)
        sys.exit(rc.returncode)
    def guard(*_):
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss > 4608*1024:
            os.write(2,b'RSS guard stopped pytest\n')
            os._exit(70)
    signal.signal(signal.SIGALRM,guard)
    signal.setitimer(signal.ITIMER_REAL,0.1,0.1)
    import pytest
    try:
        result=pytest.main()
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
    sys.exit(result)
