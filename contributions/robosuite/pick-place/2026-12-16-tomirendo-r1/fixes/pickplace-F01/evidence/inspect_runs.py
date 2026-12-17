import json,sys,itertools
from pathlib import Path
import numpy as np
sys.path[:0]=['sim/tools/lib','cases/pickplace']
from rlr_log import Log
r=Path('pjl/fixes/pickplace-F01/runs')
c=Path('pjl/cases/pickplace-R01/runs')
for folder in [c/'as_is',r/'fixed',r/'current',r/'three']:
    log=Log(str(folder))
    print(folder,'kinetic max J',log.kinetic_energy.max(),'mechanical span J',np.ptp(log.mech_energy),'warnings',log.warning_count.max(),'solver max',log.solver_niter.max(),'peak normal N',log.contact_force[:,0].max(),'final tilt deg',np.degrees(2*np.arcsin(np.linalg.norm(log.body_xquat[-1,:4,1:3],axis=1))))
for side,folder in enumerate([c/'as_is',r/'fixed']):
    import subprocess
    subprocess.run([sys.executable,__file__.replace('inspect_runs','distribution'),str(folder)],check=True)
