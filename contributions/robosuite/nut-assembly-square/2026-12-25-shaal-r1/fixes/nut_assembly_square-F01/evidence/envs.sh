#!/bin/bash
# envs.sh OUTDIR EXPORT_AS_IS EXPORT_FIXED [JOBS] : envs.py on both exports for every environment/robot below, seeds 0-1
E=$(dirname "$0"); OUT=$1; A=$2; X=$3; J=${4:-1}; mkdir -p "$OUT"
one() { rm -f "$2/$4-$5-$6-$7.json"; bash $1/on.sh $3 $1/envs.py $5 $6 $7 --out "$2/$4-$5-$6-$7.json" >"$2/$4-$5-$6-$7.log" 2>&1 || echo "FAIL $2/$4-$5-$6-$7.log"; }
export -f one
while read e r; do for s in 0 1; do echo "$E $OUT $A as_is $e $r $s"; echo "$E $OUT $X fixed $e $r $s"; done; done <<L | xargs -P $J -L 1 bash -c 'one "$@"' _
Lift Panda
Stack Panda
PickPlaceCan Panda
PickPlaceMilk Panda
PickPlaceBread Panda
PickPlaceCereal Panda
NutAssemblyRound Panda
NutAssemblySquare Panda
ToolHang Panda
Lift Jaco
PickPlaceCan Jaco
Lift Sawyer
PickPlaceBread Sawyer
PickPlaceMilk UR5e
NutAssemblyRound Sawyer
Lift IIWA
Door Panda
Wipe Panda
TwoArmLift Panda
TwoArmHandover Panda
TwoArmPegInHole Panda
TwoArmTransport Panda
L
