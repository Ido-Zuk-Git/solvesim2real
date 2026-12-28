#!/usr/bin/env bash
# The cost run of peg_insertion-F01; from the workspace root, with nothing else running.  Extra arguments go to cost.py.
F=pjl/fixes/peg_insertion-F01; B=pjl/cases/peg_insertion-R01/base.diff; PY=$(python3 sim/tools/run.py --python)
S="python3 sim/tools/run.py --no-log --base $B --seed {seed} --out {out} {fix}"
O="env CAP=3G MUJOCO_GL=disabled PYTHONHASHSEED=0 pjl/capped.sh $PY $F/evidence/envs.py {side} - --one"
exec python3 pjl/cost.py --out $F/runs/cost --fix $F/fix.diff --env "scene_panda=$S" --env "scene_sawyer=$S --variant sawyer" \
  --env "TwoArmPegInHole_Baxter=$O TwoArmPegInHole Baxter single-robot {seed} 100" --env "Lift=$O Lift Panda - {seed} 100" \
  --env "Stack=$O Stack Panda - {seed} 100" --env "NutAssembly=$O NutAssembly Sawyer - {seed} 100" --env "PickPlace=$O PickPlace Sawyer - {seed} 100" \
  --env "Door=$O Door Panda - {seed} 100" --env "Wipe=$O Wipe Panda - {seed} 100" --env "ToolHang=$O ToolHang Panda - {seed} 100" \
  --env "TwoArmLift=$O TwoArmLift Panda,Panda opposed {seed} 100" --env "TwoArmHandover=$O TwoArmHandover Panda,Panda opposed {seed} 100" \
  --env "TwoArmTransport=$O TwoArmTransport Panda,Panda opposed {seed} 100" "$@"
