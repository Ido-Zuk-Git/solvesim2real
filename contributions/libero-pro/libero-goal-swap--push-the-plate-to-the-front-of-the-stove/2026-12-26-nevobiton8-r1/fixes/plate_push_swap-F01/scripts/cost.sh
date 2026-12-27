#!/usr/bin/env bash
# cost.sh FIXDIR WITHOUT_REPO WITH_REPO OUTDIR : pjl/cost.py on the scene and stock environments; run it alone
F=$1; mkdir -p $4/repo; ln -sfn $(realpath $2) $4/repo/without; ln -sfn $(realpath $3) $4/repo/with
PY=$(python3 sim/tools/run.py --python); E="env MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1 $PY $(dirname $0)/envrun.py $4/repo/{side} --seed {seed} --out {out} --steps 500"
python3 pjl/cost.py --out $4 --fix $F/fix.diff \
 --env "scene=python3 sim/tools/run.py --no-log --base pjl/cases/plate_push_swap-R01/base.diff --seed {seed} --out {out} {fix}" \
 --env "PickPlaceCan Panda=$E --env PickPlaceCan --robots Panda" --env "Lift Sawyer (Rethink)=$E --env Lift --robots Sawyer" \
 --env "Lift UR5e (2F-85)=$E --env Lift --robots UR5e" --env "Lift IIWA (2F-140)=$E --env Lift --robots IIWA" \
 --env "TwoArmLift Baxter (2 Rethink)=$E --env TwoArmLift --robots Baxter" --env "Lift XArm7 (not changed)=$E --env Lift --robots XArm7"
