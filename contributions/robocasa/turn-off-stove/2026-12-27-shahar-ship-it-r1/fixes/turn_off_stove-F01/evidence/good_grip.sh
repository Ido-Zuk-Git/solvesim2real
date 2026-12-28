#!/usr/bin/env bash
# good_grip.sh OUTDIR NAME=EXPORT ...: good_grip.py in 20 kitchens (target 0-9, pretrain 0-9), one simulation at a time
O=$1; shift; mkdir -p "$O"; export PJL_CAP_MODE=none MUJOCO_GL=disabled CAP=4G; J=$(for s in 0 1 2 3 4 5 6 7 8 9; do echo target:$s pretrain:$s; done)
for a in "$@"; do echo "== ${a%%=*}"; pjl/capped.sh sim/env-5ce6643f3092/bin/python -W ignore pjl/fixes/turn_off_stove-F01/evidence/good_grip.py "$(cd "${a#*=}" && pwd -P)" "$O/good_grip_${a%%=*}.json" $J 2>&1 </dev/null | grep -E "RESULT|Error"; done
