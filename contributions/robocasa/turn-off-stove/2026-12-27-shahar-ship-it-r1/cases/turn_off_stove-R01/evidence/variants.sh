#!/usr/bin/env bash
# variants.sh OUT: seed 8 of the pretrain kitchens with one thing changed at a time; then the 70 N hand on ten seeds
C=pjl/cases/turn_off_stove-R01; export PJL_CAP_MODE=none MUJOCO_GL=cgl; V=$C/evidence/variants; a=""
for v in soft_only mu0.8 arm mu1.2_arm mu1.7_arm mu0.8_arm_dry0.2 demo_grip70 hand_values_count; do a="$a --push $v=$V/$v.diff"; done
python3 pjl/flip.py --out "$1/seed8" --base $C/base.diff --scene "pretrain=python3 sim/tools/run.py --variant pretrain" --push demo=$C/demo.diff $a --seeds 8
python3 pjl/flip.py --out "$1/grip70" --base $C/base.diff --scene "pretrain=python3 sim/tools/run.py --variant pretrain" --push demo=$C/demo.diff --push demo_grip70=$V/demo_grip70.diff --push hand_values_count=$V/hand_values_count.diff --seeds 0-9
