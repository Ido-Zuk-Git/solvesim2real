#!/usr/bin/env bash
# equiv_runs.sh OUTDIR FIX.diff SEND.diff: the scene with the stand-in (Isaac Lab) and with the real change (RoboDojo), several seeds
O=$1; FIX=$2; SEND=$3
RUN="python3 sim/tools/run.py"
$RUN --seed 2 --out $O/fix_2 --base none --diff $FIX | tail -c 200
$RUN --seed 2 --out $O/send_2 --base none --companion-diff $SEND | tail -c 200
for s in 5 6 0; do
  $RUN --seed $s --no-log --out $O/fix_$s --base none --diff $FIX >/dev/null
  $RUN --seed $s --no-log --out $O/send_$s --base none --companion-diff $SEND >/dev/null
done
$RUN --seed 1 --set 1 --no-log --out $O/fix_set1_1 --base none --diff $FIX >/dev/null
$RUN --seed 1 --set 1 --no-log --out $O/send_set1_1 --base none --companion-diff $SEND >/dev/null
echo done > $O/done
