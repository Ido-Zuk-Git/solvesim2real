#!/bin/bash
# cost.sh OUTDIR: the cost measurement.  "scene" is the stand-in fix.diff through $RUN; every other kitchen is the real RoboCasa branch
# (side.py: with = branch, without = sim/robocasa); Lift and Door have no RoboCasa code, so there the stand-in is timed.
F=pjl/fixes/turn_on_sink_faucet-F01
K="python3 $F/side.py {side} sim/tools/pyrun.py --base none $F/envs.py --seed {seed} --out {out} --env"
R="python3 sim/tools/pyrun.py --base none {fix} $F/envs.py --seed {seed} --out {out} --env"
exec python3 pjl/cost.py --out "$1" --fix $F/fix.diff \
 --env "scene=python3 sim/tools/run.py --no-log --base pjl/cases/turn_on_sink_faucet-R01/base.diff --seed {seed} --out {out} {fix}" \
 --env "scene_branch=python3 $F/side.py {side} sim/tools/run.py --no-log --base none --seed {seed} --out {out}" \
 --env "TurnOffSinkFaucet=$K TurnOffSinkFaucet" --env "AdjustWaterTemperature=$K AdjustWaterTemperature" \
 --env "RinseSinkBasin=$K RinseSinkBasin" --env "OpenDrawer=$K OpenDrawer" --env "TurnOnStove=$K TurnOnStove" \
 --env "Lift=$R Lift" --env "Door=$R Door"
