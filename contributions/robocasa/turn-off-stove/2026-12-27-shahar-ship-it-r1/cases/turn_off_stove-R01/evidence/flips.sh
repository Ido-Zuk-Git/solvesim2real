#!/usr/bin/env bash
# flips.sh OUT [DIFF]: the flip test on the Investigator's third (target 20-39, pretrain 10-19: 30 pairs)
C=pjl/cases/turn_off_stove-R01; F=${2:-$C/demo.diff}; export PJL_CAP_MODE=none MUJOCO_GL=cgl
python3 pjl/flip.py --out "$1" --base $C/base.diff --fix $F --harmless $C/evidence/harmless_up5.diff --harmless $C/evidence/harmless_down5.diff --all --seeds 20-29 \
  --scene "target=python3 sim/tools/run.py" \
  --scene "target+10=python3 $C/evidence/shift.py 10 python3 sim/tools/run.py" \
  --scene "pretrain-10=python3 $C/evidence/shift.py -10 python3 sim/tools/run.py --variant pretrain"
