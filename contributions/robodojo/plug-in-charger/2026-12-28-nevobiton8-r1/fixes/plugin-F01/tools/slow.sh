#!/usr/bin/env bash
# slow.sh OUTDIR SEND.diff "SEEDS": the plug task with the scene's controller at half speed, old and new gains
for n in $3; do for side in with without; do
  [ -f $1/s$n-$side/run.json ] || python3 $(dirname "$0")/task_run.py --task plug_in_charger --seed $n --side $side --companion-diff $2 --script plug_slow --out $1/s$n-$side 2>&1 | tail -c 700
done; done
