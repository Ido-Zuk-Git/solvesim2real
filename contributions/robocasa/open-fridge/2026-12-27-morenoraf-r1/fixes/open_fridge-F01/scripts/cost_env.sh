#!/bin/bash
# cost_env.sh SIDE TASK SEED OUT AS_IS_EXPORT FIXED_EXPORT: one timed run of env_run.py (100 control steps) for pjl/cost.py
[ $1 = without ] && X=$5 || X=$6
export PYTHONPATH=$X MUJOCO_GL=disabled PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 CAP=3G
exec pjl/capped.sh $(python3 sim/tools/run.py --python) -W ignore $(dirname $(realpath $0))/env_run.py $2 $3 100 $4
