#!/bin/bash
# py.sh ROBOSUITE_TREE ROBOCASA_TREE SCRIPT ARGS...: run a script on given trees with the workspace's interpreter (from the workspace root)
W=$PWD; RS=$(cd "$1" && pwd); RC=$(cd "$2" && pwd); shift 2
exec env PYTHONPATH=$RS:$RC MUJOCO_GL=${MUJOCO_GL:-disabled} PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 NUMBA_CACHE_DIR=$W/sim/.numba \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CAP=${CAP:-6G} pjl/capped.sh $(python3 sim/tools/run.py --python) -W ignore "$@"
