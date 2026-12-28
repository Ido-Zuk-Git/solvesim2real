#!/usr/bin/env bash
# others.sh OUT: what turns the knob in three more as-is runs, on other stoves (seeds of the Investigator's third); the logs are deleted again
C=pjl/cases/turn_off_stove-R01; export PJL_CAP_MODE=none MUJOCO_GL=cgl; P=sim/env-5ce6643f3092/bin/python; mkdir -p "$1"
for x in "target 22" "target 26" "pretrain 12"; do set -- "$1" $x; d="$1/$2_$3"
  python3 sim/tools/run.py --variant $2 --seed $3 --base $C/base.diff --out "$d" > /dev/null && $P $C/evidence/grip.py "$d" "$1/$2_$3.json" > /dev/null; rm -rf "$d/log" "$1/$2_$3.npz"; done
