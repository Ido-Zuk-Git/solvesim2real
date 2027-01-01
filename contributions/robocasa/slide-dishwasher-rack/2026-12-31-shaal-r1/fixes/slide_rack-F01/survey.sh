#!/usr/bin/env bash
# survey.sh PY OUT EXPORT_AS_IS EXPORT_FIX: survey.py on both exports in 4 parts at once, as-is first, then the comparison
set -u; here=$(cd "$(dirname "$0")" && pwd); PY=$1; OUT=$2; mkdir -p "$OUT"
for s in as_is fix; do
  [ $s = as_is ] && E=$3 || E=$4
  for p in 0 1 2 3; do
    CAP=3G PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$E" MUJOCO_GL=disabled \
      "$here/../../capped.sh" "$PY" -W ignore "$here/survey.py" "$OUT/$s" $p 4 > "$OUT/$s.$p.log" 2>&1 &
  done; wait
done
"$PY" "$here/survey_compare.py" "$OUT/as_is" "$OUT/fix" "$OUT/survey.md" > /dev/null
