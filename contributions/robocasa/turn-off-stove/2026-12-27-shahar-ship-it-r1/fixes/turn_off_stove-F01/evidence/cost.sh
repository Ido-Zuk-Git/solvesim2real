#!/usr/bin/env bash
# cost.sh OUT FIX.diff WITHOUT_EXPORT WITH_EXPORT: pjl/cost.py on the scene and four other environments (Lift: no knob; the others are kitchens)
export PJL_CAP_MODE=none MUJOCO_GL=disabled CAP=4G; C=pjl/cases/turn_off_stove-R01; H=pjl/fixes/turn_off_stove-F01/evidence; mkdir -p "$1"
ln -sfn "$(cd "$3" && pwd -P)" "$1/without"; ln -sfn "$(cd "$4" && pwd -P)" "$1/with"
a=(); for e in Lift OpenDrawer TurnOnToasterOven TurnOnBlender; do a+=(--env "$e=pjl/capped.sh sim/env-5ce6643f3092/bin/python -W ignore $H/env.py --export $1/{side} --env $e --seed {seed} --out {out}"); done
python3 pjl/cost.py --out "$1" --fix "$2" --env "scene=python3 sim/tools/run.py --no-log --base $C/base.diff --seed {seed} --out {out} {fix}" "${a[@]}"
