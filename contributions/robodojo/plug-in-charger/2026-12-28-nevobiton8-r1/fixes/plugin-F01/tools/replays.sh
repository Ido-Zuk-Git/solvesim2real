#!/usr/bin/env bash
# replays.sh OUTDIR SEND.diff DEMODIR: 200 steps of the published demonstration 0 of six X5 tasks, with the old and the new gains
O=$1; SEND=$2; D=$3; H=$(dirname "$0")
for t in plug_in_charger stack_blocks stack_bowls insert_tubes push_T play_tic_tac_toe; do
  for side in without with; do
    [ -f $O/$t-$side/run.json ] || python3 $H/task_run.py --task $t --seed 0 --side $side --companion-diff $SEND --steps 200 \
      --replay $D/$t/arx_x5/data/episode_0000000.hdf5 --out $O/$t-$side 2>&1 | tail -c 1500
  done
done
