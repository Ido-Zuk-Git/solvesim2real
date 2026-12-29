#!/usr/bin/env bash
# repeat.sh OUTDIR FIX.diff SEND.diff DEMODIR: is an episode repeatable from process to process, after one reset and after two?
D=$4/play_tic_tac_toe/arx_x5/data/episode_0000000.hdf5; H=$(dirname "$0")
for r in 1 2; do
  A="--task play_tic_tac_toe --seed 1 --resets $r --steps 60 --replay $D"
  python3 $H/task_run.py $A --side without --out $1/r$r-old_a | tail -c 80
  python3 $H/task_run.py $A --side without --out $1/r$r-old_b | tail -c 80
done
A="--task play_tic_tac_toe --seed 1 --resets 1 --steps 60 --replay $D"
python3 $H/task_run.py $A --diff $2 --out $1/r1-stand_in | tail -c 80
python3 $H/task_run.py $A --companion-diff $3 --out $1/r1-send | tail -c 80
