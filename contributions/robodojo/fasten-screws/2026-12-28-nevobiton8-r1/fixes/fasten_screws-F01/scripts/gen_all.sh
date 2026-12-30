#!/bin/bash
# gen_all.sh GEN_DIR   the other tasks on GEN_DIR/stock and GEN_DIR/fixed, 150 control steps (two at a time); lines in GEN_DIR/results.txt
cd "$(dirname "$0")/../../../.."; G=$1; S=pjl/fixes/fasten_screws-F01/scripts
for t in match_and_pick_from_conveyor pick_from_conveyor_by_image insert_key plug_in_charger push_T; do for s in stock fixed; do echo $s $t; done; done | xargs -P 2 -L 1 bash -c 'python3 $1/gen_run.py $0 $2 $3 0 150 2>/dev/null >> $0/results.txt' $G $S
echo DONE >> $G/results.txt
