#!/usr/bin/env bash
# survey.sh BASE_REPO FIX_REPO OUTDIR [random|lift] : envrun.py on both, one run at a time; then survey_table.py OUTDIR
PY=$(python3 sim/tools/run.py --python); D=$(dirname "$0"); O=$3; W=${4:-all}; export MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1
one() { local n s side r; n=$1; s=$2; shift 2; for side in without with; do r=$B; [ $side = with ] && r=$X; $PY $D/envrun.py $r "$@" --seed $s --out $O/$n/$s/$side > $O/last.log 2>&1 || { echo "FAILED $n $s $side"; tail -2 $O/last.log; }; done; }
B=$1; X=$2; mkdir -p $O
if [ $W != lift ]; then for s in 0; do
  for e in Lift Stack NutAssemblySquare PickPlaceCan Door Wipe ToolHang; do one random_${e}_Panda $s --env $e --robots Panda; done
  for r in Sawyer UR5e Kinova3 IIWA Baxter Tiago Jaco XArm7 SpotWithArmFloating; do one random_Lift_$r $s --env Lift --robots $r; done
  one random_TwoArmLift_PandaSawyer $s --env TwoArmLift --robots Panda Sawyer
done; fi
if [ $W != random ]; then for r in Panda Sawyer UR5e Kinova3 IIWA; do for o in 0 0.012; do for s in 0 1 2; do one lift_${r}_$o $s --env Lift --robots $r --mode lift --offset $o; done; done; done; fi
