#!/bin/bash
# grip_force.sh OUTDIR DIFFDIR FORCE : at FORCE (30 or 70) N per finger, the flip test (seeds 0-19, both placements, harmless controls) and logged
# runs of seeds 4 and 7. Finished flip runs are kept. The two forces are independent and may run at once; $PJL_SLOTS limits the runs at once.
C=pjl/cases/nut_assembly_square-R01; OUT=$1; D=$2; f=$3; R="python3 sim/tools/run.py"; PY=sim/env-5ce6643f3092/bin/python; mkdir -p "$OUT"
one() { [ $1 = corrected ] && x="--diff $C/demo.diff" || x=; d=$OUT/log$f/$1_$2
  { $R --seed $2 --out $d --base $D/grip$f.diff $x > /dev/null && $PY $C/evidence/twist.py $OUT/twist${f}_$1_$2.csv $d; } || echo "FAIL $d"; }
for s in 4 7; do for x in as_is corrected; do one $x $s & done; done
python3 pjl/flip.py --out $OUT/flips$f --base $D/grip$f.diff --fix $C/demo.diff --harmless $D/harmless_up.diff --harmless $D/harmless_down.diff --seeds 0-19 --scene "scene=$R" --scene "reset=$R --placement reset"
wait; echo DONE $f
