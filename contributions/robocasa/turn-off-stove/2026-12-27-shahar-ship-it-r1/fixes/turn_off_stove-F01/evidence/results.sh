#!/usr/bin/env bash
# results.sh OUT FIX.diff: success of the scene as is and with the fix (and the demo correction) on all 60 + 30 seeds
export PJL_CAP_MODE=none MUJOCO_GL=cgl; C=pjl/cases/turn_off_stove-R01
python3 pjl/flip.py --out "$1/target" --base $C/base.diff --push fix="$2" --push demo=$C/demo.diff --seeds 0-59 --scene "target=python3 sim/tools/run.py"
python3 pjl/flip.py --out "$1/pretrain" --base $C/base.diff --push fix="$2" --push demo=$C/demo.diff --seeds 0-29 --scene "pretrain=python3 sim/tools/run.py --variant pretrain"
