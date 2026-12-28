#!/usr/bin/env bash
# envs.sh OUT WITHOUT_EXPORT WITH_EXPORT TABLE.md: other environments, one at a time
export PJL_CAP_MODE=none MUJOCO_GL=disabled CAP=4G; H=pjl/fixes/turn_off_stove-F01/evidence; PY=sim/env-5ce6643f3092/bin/python
for es in Lift:0 Door:0 TurnOnStove:2 TurnOnToasterOven:3 TurnOnToaster:4 AdjustToasterOvenTemperature:5 PreheatOven:6 TurnOnMicrowave:7 TurnOnBlender:8 TurnOnSinkFaucet:1 OpenDrawer:9 PickPlaceCounterToSink:0; do
  for s in without with; do [ $s = with ] && X=$3 || X=$2
    pjl/capped.sh $PY -W ignore $H/env.py --export $X --env ${es%:*} --seed ${es#*:} --out "$1/${es/:/-}/$s" 2>&1 | grep -vE "robosuite|WARN|capped" | tail -3; done; done
$PY $H/envs_compare.py "$1" "$4"
