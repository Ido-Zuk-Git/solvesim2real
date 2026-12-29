#!/usr/bin/env bash
# cost of send.diff: a fixed number of steps of recorded motions in three tasks (the X5 in all, its wrist turning in insert_key).
#  insert_key uses layout 0 for every pair (the only one fetched).
F=pjl/fixes/plugin-F01
export PJL_VERSION=$PWD/$F/tools/version.assets.json PJL_TMP=$PWD/$F/runs/exports
D=$F/runs/assets/data/RoboDojo
E=()
for x in "plug_in_charger {seed} 150" "insert_key 0 150" "stack_blocks {seed} 150"; do
  read -r t s n <<< "$x"
  E+=(--env "$t=python3 $F/tools/task_run.py --task $t --seed $s --out {out} --side {side} --companion-diff $F/send.diff --steps $n --replay $D/$t/arx_x5/data/episode_0000000.hdf5")
done
python3 pjl/cost.py --out ${1:-$F/runs/cost} --fix $F/send.diff "${E[@]}"
