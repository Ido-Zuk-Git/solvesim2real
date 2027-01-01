#!/usr/bin/env bash
# cost.sh OUT PY EXPORT_AS_IS EXPORT_FIX CASEDIR FIX.diff: pjl/cost.py on the scene, its variant and 5 of robosuite's own environments
T="$(dirname "$0")/timing.sh $2 $3 $4 {side}"
exec python3 pjl/cost.py --out "$1" --fix "$6" \
  --env "scene=python3 sim/tools/run.py --no-log --base $5/base.diff --seed {seed} --out {out} {fix}" \
  --env "target=python3 sim/tools/run.py --split target --no-log --base $5/base.diff --seed {seed} --out {out} {fix}" \
  --env "Lift Panda stops=$T Lift Panda noise 600" \
  --env "Lift Panda inside=$T Lift Panda still 600" \
  --env "Lift Sawyer=$T Lift Sawyer noise 600" \
  --env "NutAssembly Panda inside=$T NutAssembly Panda still 600" \
  --env "TwoArmLift 2 Panda inside=$T TwoArmLift Panda,Panda still 600"
