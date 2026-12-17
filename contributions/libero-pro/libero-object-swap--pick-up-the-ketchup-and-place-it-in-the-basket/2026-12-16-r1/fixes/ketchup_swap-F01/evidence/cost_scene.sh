#!/usr/bin/env bash
# Scene cost: $RUN --no-log on seeds 0-9, without vs with the fix, interleaved (order alternates per repeat).
cd <workspace>
F=pjl/fixes/ketchup_swap-F01; C=pjl/cases/ketchup_swap-R01; REPS=${REPS:-3}
for r in $(seq ${R0:-1} $REPS); do
  for s in 0 1 2 3 4 5 6 7 8 9; do
    if (( r % 2 )); then order="without with"; else order="with without"; fi
    for side in $order; do
      d=$F/runs/cost/${side}_s${s}_r${r}
      if [ $side = with ]; then
        python3 sim/tools/run.py --seed $s --out $d --base $C/base.diff --diff $F/fix.diff --no-log > /dev/null 2>$d.err
      else
        python3 sim/tools/run.py --seed $s --out $d --base $C/base.diff --no-log > /dev/null 2>$d.err
      fi
    done
  done
done
echo done
