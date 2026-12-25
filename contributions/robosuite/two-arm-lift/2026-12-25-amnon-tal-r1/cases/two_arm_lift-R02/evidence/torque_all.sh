#!/bin/bash
# torque_all.sh OUTDIR EXPORT_AS_IS EXPORT_CORRECTED : torque.py in six environments, six at a time (about 30 s)
O=$1; H=$(dirname "$0"); mkdir -p "$O"; i=0
for e in TwoArmLift:opposed TwoArmLift:parallel Lift Stack Door NutAssembly; do for k in as_is corrected; do
  X=$2; [ $k = corrected ] && X=$3
  PYTHONPATH=$X MUJOCO_GL=disabled OMP_NUM_THREADS=1 CAP=1500M pjl/capped.sh ${PY:-sim/env-5ce6643f3092/bin/python} "$H/torque.py" "$O/${e/:/_}_$k.csv" $e >"$O/${e/:/_}_$k.out" 2>&1 &
  i=$((i+1)); [ $((i%6)) = 0 ] && wait
done; done; wait
{ echo "| run | $(head -1 "$O/Lift_as_is.csv" | sed 's/,/ | /g') |"; echo "|---|---|---|---|---|---|---|---|"; for f in "$O"/*_is.csv "$O"/*_corrected.csv; do tail -n +2 "$f" | sed "s/,/ | /g; s/^/| $(basename $f .csv | sed 's/.*_\(is\|corrected\)$/\1/') | /; s/$/ |/"; done; } | sed "s/^| is |/| as is |/" | tee "$O/table.md"
