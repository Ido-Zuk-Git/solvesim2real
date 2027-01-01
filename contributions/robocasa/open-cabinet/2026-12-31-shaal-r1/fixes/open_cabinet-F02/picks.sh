#!/bin/bash
# picks.sh TREES.txt OUTDIR SEEDS JOBS: pick_survey.py for every tree (lines "name path") and task, JOBS at once
F=pjl/fixes/open_cabinet-F02; mkdir -p "$2"
while read n t; do for e in Lift Stack PickPlaceMilk PickPlaceBread PickPlaceCereal PickPlaceCan NutAssemblySquare NutAssemblyRound; do echo "$n $t $e"; done; done < "$1" |
xargs -P "$4" -L 1 bash -c 'F=pjl/fixes/open_cabinet-F02; $F/../open_cabinet-F01/py.sh "$3" sim/.exports/robocasa-8471065f52d0 $F/pick_survey.py "$0/$2_$4.json" "$1" "$4" 2>&1 | grep held | sed "s/^/$2 /" > "$0/$2_$4.txt"' "$2" "$3"
cat "$2"/*.txt | sort -k2,2 -s > "$2/table.txt"
