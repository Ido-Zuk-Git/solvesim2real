#!/usr/bin/env bash
# key.sh FIXDIR OUTDIR EVIDENCE : the case's key measurement (seed 25), base+fix.diff and current.diff, and the finger numbers
RUN="python3 sim/tools/run.py"; PY=$(python3 sim/tools/run.py --python); C=pjl/cases/plate_push_swap-R01; F=$1; O=$2; E=$3; mkdir -p $E
$RUN --seed 25 --out $O/as_is --base $C/base.diff; $RUN --seed 25 --out $O/fixed --base $C/base.diff --diff $F/fix.diff; $RUN --seed 25 --out $O/current --base $F/current.diff
$PY $C/evidence/fingers.py $O/as_is $O/fixed $O/current --out $E/fingers.json
$PY $C/evidence/moment.py $O/fixed 6.4 --out $E/moment_fixed.json
