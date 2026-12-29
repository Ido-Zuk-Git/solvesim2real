#!/bin/bash
# cost.sh FIXDIR CASEDIR AS_IS_EXPORT FIXED_EXPORT OUT
F=$1; C=$2; E="$F/scripts/cost_env.sh {side}"; T="{seed} {out} $3 $4"; export PJL_CAP_SIM=3G
python3 pjl/cost.py --out $5 --fix $F/fix.diff --env "scene=python3 sim/tools/run.py --no-log --base $C/base.diff --seed {seed} --out {out} {fix}" \
  --env "french=python3 sim/tools/run.py --variant french --no-log --base $C/base.diff --seed {seed} --out {out} {fix}" \
  --env "CloseFridge=$E CloseFridge $T" --env "FreezeIceTray=$E FreezeIceTray $T" --env "OpenCabinet=$E OpenCabinet $T" --env "PickPlaceCounterToSink=$E PickPlaceCounterToSink $T"
