#!/usr/bin/env bash
# env_tests.sh BASE_REPO FIX_REPO OUTDIR : env_test.py for both tests and every environment with the fix; the base only where the fix does not pass
PY=$(python3 sim/tools/run.py --python); D=$(dirname "$0"); O=$3; mkdir -p $O; : > $O/env_tests.txt; export MUJOCO_GL=osmesa PYTHONDONTWRITEBYTECODE=1
for t in all_environments env_determinism; do for e in $($PY $D/env_test.py $2 $t list 2>/dev/null | tail -1); do
  $PY $D/env_test.py $2 $t $e > $O/$t-$e-fix.log 2>&1; r=$?; b=-; [ $r = 0 ] || { $PY $D/env_test.py $1 $t $e > $O/$t-$e-base.log 2>&1; b=$?; }
  echo "$t $e fix_exit=$r base_exit=$b" >> $O/env_tests.txt; done; done
