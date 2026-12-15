#!/usr/bin/env bash
# Robotiq85 lift success with perturbed grasp offsets (+-0.1 mm), seeds 0-9: Panda + Robotiq85Gripper and Kinova3
# (default Robotiq85), as is (A) vs fixed (F), with --diag. The offset-0 runs are in generality2.sh / lift_success.sh.
# usage: [SIDES="A F"] lift_perturbed.sh OUTDIR EXPORT_A EXPORT_F
set -u
OUT=$1; EA=$2; EF=$3
PY=$(python3 pjl/run.py --python); S=pjl/fixes/cube_lifting-F01/scripts/spread.py
mkdir -p $OUT
run() { local name=$1; shift
  for side in ${SIDES:-A F}; do local E=$([ $side = A ] && echo $EA || echo $EF)
    MUJOCO_GL=disabled PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E CAP=3G pjl/capped.sh $PY $S --diag --out $OUT/${name}__$side.json "$@" > /dev/null 2>&1 || echo "FAIL $name $side" >> $OUT/failures.txt; done; }
for s in 0 1 2 3 4 5 6 7 8 9; do
  for o in -0.0001 0.0001; do
    run grasp_Lift_R85o${o}_s$s --env Lift --gripper Robotiq85Gripper --seed $s --offset $o --depth -0.01
    run grasp_Lift_Kin3o${o}_s$s --env Lift --robots Kinova3 --seed $s --offset $o --depth -0.01
  done
done
echo done > $OUT/DONE
