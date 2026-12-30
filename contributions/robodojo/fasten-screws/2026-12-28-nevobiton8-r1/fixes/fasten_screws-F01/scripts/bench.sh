#!/bin/bash
# bench.sh OUT_DIR NAME SEED NFREE JSON [bench_run options]   one scene: make it, run it (slot and cap of the scene tools); columns: push: through/excess/beside of n
W=$(cd "$(dirname "$0")/../../../.." && pwd); S=$W/pjl/fixes/fasten_screws-F01/scripts; O=$(realpath -m $1); mkdir -p $O; A=$W/sim/exports/00c3d9aa9e475fac/Assets/Object/RoboDojo; PY=$W/sim/env-c178b386181a/bin/python
(source $W/pjl/scout/runs/r01/usdenv.sh; flock $O/.lock $PY $S/bench_make.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $O $2 $3 $4 "$5" > $O/$2.make 2>&1) || { tail -5 $O/$2.make; exit 1; }
export PJL_SLOTS=2; exec python3 - $W $S $O $2 "${@:6}" <<'P'
import sys; W, S, O, n = sys.argv[1:5]; sys.path[:0] = [W + "/sim/tools"]; sys.dont_write_bytecode = True
from rd import *
v = version(); slot = acquire_slot("bench"); e = sim_env(v, Path(W + "/sim/exports/00c3d9aa9e475fac"))
import os; 
if os.environ.get("BENCH_PRELOAD"): e["LD_PRELOAD"] = os.path.join(W, os.environ["BENCH_PRELOAD"])
lib = os.environ.get("BENCH_GPULIB")   # another build of libPhysXGpu_64.so, bound over the shipped one in a private mount namespace
pre = ["unshare", "-rm", "env", "OMNI_KIT_ALLOW_ROOT=1", "bash", "-c", 'mount --bind "$0" "$1" && shift && exec "$@"', os.path.join(W, lib), W + "/sim/env-c178b386181a/lib/python3.11/site-packages/isaacsim/extscache/omni.physx.foundation-107.3.26+107.3.3.lx64.r.cp311.u353/bin/libPhysXGpu_64.so"] if lib else []
r = run_capped(pre + [str(python(v)), S + "/bench_run.py", f"{O}/{n}", *sys.argv[5:]], env=e, cwd=O, timeout=1500); t = (r.stdout or "") + (r.stderr or ""); open(f"{O}/{n}.log", "w").write(t); slot.close()
print(f"## {n} exit {r.returncode} physx_errors {len(physx_errors(t))}", *[l for l in t.splitlines() if l.startswith(("RESULT", "STEP", "load", "LIB"))], *physx_errors(t)[:2], sep="\n")
P
