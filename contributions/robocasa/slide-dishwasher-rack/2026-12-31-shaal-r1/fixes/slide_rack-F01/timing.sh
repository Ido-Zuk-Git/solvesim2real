#!/usr/bin/env bash
# timing.sh PY EXPORT_AS_IS EXPORT_FIX without|with ENV ROBOTS POLICY STEPS: timing.py on the export of that side
[ "$4" = with ] && E=$3 || E=$2
here=$(cd "$(dirname "$0")" && pwd)
CAP=3G PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$E" MUJOCO_GL=disabled \
  exec "$here/../../capped.sh" "$1" -W ignore "$here/timing.py" "$5" "$6" "$7" "$8" 2>/dev/null
