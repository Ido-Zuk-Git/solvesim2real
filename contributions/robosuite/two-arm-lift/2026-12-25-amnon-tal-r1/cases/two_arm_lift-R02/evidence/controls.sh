#!/bin/bash
# controls.sh OUT.md EXPORT_AS_IS : torque.py with one change at a time, on the as-is model (about 10 s)
T=$(mktemp -d); H=$(dirname "$0"); export PYTHONPATH=$2 MUJOCO_GL=disabled OMP_NUM_THREADS=1 CAP=1500M
for e in Lift TwoArmLift:opposed; do for c in none gap1um mu0 pyramidal step0.5ms tight; do
 pjl/capped.sh ${PY:-sim/env-5ce6643f3092/bin/python} "$H/torque.py" "$T/${e/:/_}~$c.csv" $e 80 $c >/dev/null 2>&1 & done; wait; done
{ echo "| environment | change to the as-is model | robot | touch fraction | max speed of joint 0 at 80 N m, rad/s |"; echo "|---|---|---|---|---|"
for f in "$T"/*.csv; do case $f in *traj*) continue;; esac; b=$(basename "$f" .csv); tail -n +2 "$f" | awk -F, -v c="${b#*~}" '{print "| "$1" | "c" | "$2" | "$5" | "$6" |"}'; done; } | tee "$1"; rm -r "$T"
