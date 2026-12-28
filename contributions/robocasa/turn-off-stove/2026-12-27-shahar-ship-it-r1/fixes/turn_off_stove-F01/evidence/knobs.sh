#!/usr/bin/env bash
# knobs.sh OUTDIR NAME=EXPORT ...: knobs.py on each export, at once (small models, one core and < 1 GB each)
O=$1; shift; mkdir -p "$O"; export MUJOCO_GL=disabled
for a in "$@"; do n=${a%%=*}; ( sim/env-5ce6643f3092/bin/python pjl/fixes/turn_off_stove-F01/evidence/knobs.py "$(cd "${a#*=}" && pwd -P)" "$O/knobs_$n.json" </dev/null > "$O/knobs_$n.log" 2>&1 ) & done; wait
for a in "$@"; do n=${a%%=*}; echo "== $n"; grep -vE "robosuite|WARNING" "$O/knobs_$n.log" | tail -12; done
