#!/usr/bin/env bash
# models.sh OUTDIR FIX.diff SEND.diff DEMODIR: the compiled drives and a replay after two resets, stand-in against real change, on the
# task that has the Franka arm as well
D=$4/play_tic_tac_toe/arx_x5/data/episode_0000000.hdf5; H=$(dirname "$0")
A="--task play_tic_tac_toe --seed 1 --resets 2 --steps 60 --replay $D"
python3 $H/task_run.py $A --diff $2 --out $1/stand_in | tail -c 300
python3 $H/task_run.py $A --companion-diff $3 --out $1/send | tail -c 300
python3 $H/task_run.py $A --side without --out $1/old | tail -c 300
