#!/usr/bin/env bash
# RobotiqThreeFinger lift success, seeds 0-9 at grasp offsets 0.0099 / 0.01 / 0.0101 m, and its Dexterous variant
# (offset 0, depth -0.03), as is (A) vs fixed (F), with --diag. Names as in runs/gen3.
# usage: [SIDES="A F"] lift_r3f.sh OUTDIR EXPORT_A EXPORT_F
set -u
OUT=$1; EA=$2; EF=$3
PY=$(python3 pjl/run.py --python); S=pjl/fixes/cube_lifting-F01/scripts/spread.py
mkdir -p $OUT
run() { local name=$1; shift
  for side in ${SIDES:-A F}; do local E=$([ $side = A ] && echo $EA || echo $EF)
    MUJOCO_GL=disabled PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E CAP=3G pjl/capped.sh $PY $S --diag --out $OUT/${name}__$side.json "$@" > /dev/null 2>&1 || echo "FAIL $name $side" >> $OUT/failures.txt; done; }
for s in 0 1 2 3 4 5 6 7 8 9; do
  run grasp_Lift_R3F_s$s --env Lift --gripper RobotiqThreeFingerGripper --seed $s --offset 0.01
  run grasp_Lift_R3Fo0.0099_s$s --env Lift --gripper RobotiqThreeFingerGripper --seed $s --offset 0.0099
  run grasp_Lift_R3Fo0.0101_s$s --env Lift --gripper RobotiqThreeFingerGripper --seed $s --offset 0.0101
  run grasp_Lift_R3FDex_s$s --env Lift --gripper RobotiqThreeFingerDexterousGripper --seed $s --offset 0 --depth -0.03
done
echo done > $OUT/DONE
