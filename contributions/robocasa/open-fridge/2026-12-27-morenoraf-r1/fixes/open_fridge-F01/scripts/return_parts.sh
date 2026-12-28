#!/bin/bash
# return_parts.sh FIXDIR CASEDIR OUT SINGLE_SEEDS FRENCH_SEEDS: each part alone, and the demo's loaded door, on the episodes that the fix changes
F=$1; C=$2; O=$3; export PJL_CAP_SIM=3G; P="--base $C/base.diff --push seal=$F/runs/seal_only.diff --push mass=$F/runs/mass_only.diff --push loaded_demo=$C/demo.diff"
python3 pjl/flip.py --out $O/parts_single $P --seeds $4 & python3 pjl/flip.py --out $O/parts_french $P --seeds $5 --scene "french=python3 sim/tools/run.py --variant french" & wait
