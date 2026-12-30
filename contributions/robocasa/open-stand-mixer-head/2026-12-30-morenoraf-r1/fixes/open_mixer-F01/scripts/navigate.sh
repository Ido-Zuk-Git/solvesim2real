#!/bin/bash
# navigate.sh OUTDIR PATH_WITHOUT PATH_STANDIN PATH_FIX SEEDS...: NavigateKitchen on the three versions, 4 at once, then the table (OUTDIR/navigate.md)
O=$1; W=$2; I=$3; X=$4; shift 4; D=$(dirname "$0"); PY=$(python3 sim/tools/run.py --python); mkdir -p $O; export CAP=3G MUJOCO_GL=disabled
for s in "$@"; do for v in without:$W standin:$I fix:$X; do
 echo "PYTHONPATH=${v#*:} python3 $D/slotrun.py $O/${s}_${v%%:*}.txt $PY -W ignore $D/navigate.py $O/${s}_${v%%:*}.npz $s"; done; done | xargs -P 4 -d '\n' -I{} bash -c '{}'
$PY $D/navigate.py --compare $O > $O/navigate.md
