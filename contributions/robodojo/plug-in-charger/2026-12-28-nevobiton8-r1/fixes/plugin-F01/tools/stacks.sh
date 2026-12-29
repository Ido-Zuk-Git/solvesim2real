#!/usr/bin/env bash
# stacks.sh OUTDIR SEND.diff "SEEDS": the scripted block-stacking task with the old and the new gains
for n in $3; do for side in without with; do
  [ -f $1/s$n-$side/run.json ] || python3 $(dirname "$0")/task_run.py --task stack_blocks --seed $n --side $side --companion-diff $2 --script stack_blocks --out $1/s$n-$side 2>&1 | tail -c 700
done; done
