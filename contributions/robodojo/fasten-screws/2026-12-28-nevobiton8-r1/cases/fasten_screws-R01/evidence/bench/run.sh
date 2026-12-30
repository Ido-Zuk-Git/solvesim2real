#!/bin/bash
# run.sh DIR SCENE OUTNAME [extra args]   one bench process, under the machine-wide slot and memory cap, with the environment of sim_env
W=<workspace>; B=$W/pjl/cases/fasten_screws-R01/runs/bench
exec python3 - "$@" <<'P'
import sys,os,subprocess
W="<workspace>";sys.path[:0]=[W+"/sim/tools"];sys.dont_write_bytecode=True
from rd import *
from pathlib import Path
v=version();exp=Path(W+"/sim/exports/00c3d9aa9e475fac");B=W+"/pjl/cases/fasten_screws-R01/runs/bench"
d,s,o=sys.argv[1:4];slot=acquire_slot("bench")
r=run_capped([str(python(v)),B+"/run_scene.py",f"{B}/{d}/{s}.usda",f"{B}/{d}/{o}.csv",*sys.argv[4:]],env=sim_env(v,exp),cwd=B,timeout=1500)
t=(r.stdout or "")+(r.stderr or "");open(f"{B}/{d}/{o}.log","w").write(t);slot.close()
print(o,"exit",r.returncode,"physx_errors",len(physx_errors(t)));print("\n".join(l for l in t.splitlines() if "RESULT" in l or "deeper" in l))
P
