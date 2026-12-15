#!/usr/bin/env bash
# Generality spread (F1) of the final fix: each config on the as-is export (A) and the fix export (F), with --diag.
# usage: [SIDES="A F"] generality2.sh OUTDIR EXPORT_A EXPORT_F   (SIDES=F runs only the fix export)
set -u
OUT=$1; EA=$2; EF=$3
PY=$(python3 pjl/run.py --python); S=pjl/fixes/cube_lifting-F01/scripts/spread.py
mkdir -p $OUT
run() { # name args...
  local name=$1; shift
  for side in ${SIDES:-A F}; do
    local E=$([ $side = A ] && echo $EA || echo $EF)
    MUJOCO_GL=disabled PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E CAP=3G pjl/capped.sh $PY $S --diag --out $OUT/${name}__$side.json "$@" > $OUT/${name}__$side.log 2>&1 || echo "FAIL $name $side" >> $OUT/failures.txt
  done
}
for s in 0 1 2; do
  run grasp_Lift_PandaGripper_s$s --env Lift --seed $s
  run grasp_Lift_RethinkGripper_s$s --env Lift --gripper RethinkGripper --seed $s
  run grasp_Lift_Robotiq140Gripper_s$s --env Lift --gripper Robotiq140Gripper --seed $s
  run grasp_Lift_Robotiq85Gripper_s$s --env Lift --gripper Robotiq85Gripper --seed $s --offset 0 --depth -0.01
  run grasp_Lift_RobotiqThreeFingerGripper_s$s --env Lift --gripper RobotiqThreeFingerGripper --seed $s
  run grasp_Lift_RobotiqThreeFingerDexterousGripper_s$s --env Lift --gripper RobotiqThreeFingerDexterousGripper --seed $s --offset 0 --depth -0.03
  run grasp_Lift_XArm7Gripper_s$s --env Lift --gripper XArm7Gripper --seed $s --depth 0.01
  run grasp_Lift_robotSawyer_s$s --env Lift --robots Sawyer --seed $s --offset 0 --depth -0.01
  run grasp_Lift_robotIIWA_s$s --env Lift --robots IIWA --seed $s
  run grasp_Lift_robotKinova3_s$s --env Lift --robots Kinova3 --seed $s --offset 0 --depth -0.01
  run grasp_Stack_s$s --env Stack --seed $s
  run grasp_PickPlaceCan_s$s --env PickPlaceCan --seed $s
done
for g in JacoThreeFingerGripper JacoThreeFingerDexterousGripper BDGripper InspireRightHand FourierRightHand SuctionGripper; do
  run grasp_Lift_${g}_s0 --env Lift --gripper $g --seed 0
done
run grasp_Lift_robotJaco_s0 --env Lift --robots Jaco --seed 0
run grasp_Lift_robotUR5e_s0 --env Lift --robots UR5e --seed 0
for e in Lift Stack NutAssembly PickPlace Door Wipe ToolHang; do run random_${e} --env $e --mode random --steps 200; done
for r in Sawyer Jaco Kinova3 IIWA UR5e; do run random_Lift_robot$r --env Lift --robots $r --mode random --steps 200; done
for e in TwoArmLift TwoArmPegInHole TwoArmHandover TwoArmTransport; do run random_${e} --env $e --robots Panda,Panda --mode random --steps 200; done
run random_TwoArmLift_Baxter --env TwoArmLift --robots Baxter --mode random --steps 200
echo done > $OUT/DONE
