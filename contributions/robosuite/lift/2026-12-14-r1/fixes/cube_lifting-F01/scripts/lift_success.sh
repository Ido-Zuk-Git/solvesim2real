#!/usr/bin/env bash
# Lift success and hold creep over seeds 3-9 (seeds 0-2 are in generality2.sh) for the grippers/robots where the fix
# acts, as is (A) vs fixed (F), with --diag.  usage: [SIDES="A F"] [COUPLED=1] lift_success.sh OUTDIR EXPORT_A EXPORT_F
# COUPLED=1 runs only the equality-coupled grippers (Robotiq140, RobotiqThreeFinger(+Dexterous), XArm7) instead.
set -u
OUT=$1; EA=$2; EF=$3
PY=$(python3 pjl/run.py --python); S=pjl/fixes/cube_lifting-F01/scripts/spread.py
mkdir -p $OUT
run() { local name=$1; shift
  for side in ${SIDES:-A F}; do local E=$([ $side = A ] && echo $EA || echo $EF)
    MUJOCO_GL=disabled PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E CAP=3G pjl/capped.sh $PY $S --diag --out $OUT/${name}__$side.json "$@" > /dev/null 2>&1 || echo "FAIL $name $side" >> $OUT/failures.txt; done; }
if [ "${COUPLED:-0}" = 1 ]; then for s in 3 4 5 6 7 8 9; do
  run grasp_Lift_Robotiq140Gripper_s$s --env Lift --gripper Robotiq140Gripper --seed $s
  run grasp_Lift_RobotiqThreeFingerGripper_s$s --env Lift --gripper RobotiqThreeFingerGripper --seed $s
  run grasp_Lift_RobotiqThreeFingerDexterousGripper_s$s --env Lift --gripper RobotiqThreeFingerDexterousGripper --seed $s --offset 0 --depth -0.03
  run grasp_Lift_XArm7Gripper_s$s --env Lift --gripper XArm7Gripper --seed $s --depth 0.01
done; echo done > $OUT/DONE; exit 0; fi
for s in 3 4 5 6 7 8 9; do
  run grasp_Lift_PandaGripper_s$s --env Lift --seed $s
  run grasp_Lift_RethinkGripper_s$s --env Lift --gripper RethinkGripper --seed $s
  run grasp_Lift_Robotiq85Gripper_s$s --env Lift --gripper Robotiq85Gripper --seed $s --offset 0 --depth -0.01
  run grasp_Lift_robotSawyer_s$s --env Lift --robots Sawyer --seed $s --offset 0 --depth -0.01
  run grasp_Lift_robotKinova3_s$s --env Lift --robots Kinova3 --seed $s --offset 0 --depth -0.01
  run grasp_Stack_s$s --env Stack --seed $s
  run grasp_PickPlaceCan_s$s --env PickPlaceCan --seed $s
done
echo done > $OUT/DONE
