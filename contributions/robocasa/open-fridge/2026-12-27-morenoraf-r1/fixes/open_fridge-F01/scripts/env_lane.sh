#!/bin/bash
# env_lane.sh OUTDIR AS_IS_EXPORT FIXED_EXPORT STEPS TASK:SEED ...: env_run.py on both exports, environment as sim/tools/run.py sets it
O=$1; A=$2; B=$3; N=$4; shift 4; H=$(dirname $(realpath $0)); PY=$(python3 sim/tools/run.py --python)
export MUJOCO_GL=disabled PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
for x in "$@"; do t=${x%%:*}; s=${x##*:}
  for v in a:$A b:$B; do PYTHONPATH=${v#*:} CAP=3G pjl/capped.sh $PY -W ignore $H/env_run.py $t $s $N $O/${v%%:*}/$t$s 2>&1 | grep '^{\|Error'; done; done
