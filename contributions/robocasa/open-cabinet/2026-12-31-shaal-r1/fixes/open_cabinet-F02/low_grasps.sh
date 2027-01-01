#!/bin/bash
# low_grasps.sh TREES.txt OUTDIR JOBS: low_grasps.py for every tree (lines "name path"), low object and height, 12 seeds each (NutAssemblySquare 24); writes OUTDIR/table.md
F=pjl/fixes/open_cabinet-F02; mkdir -p "$2"
while read n t; do for z in 0 -2 -4 -6 -8 -10; do for e in "NutAssemblySquare 0 24" "NutAssemblyRound 0 12" "LiftPlate 0 12" "ToolHangTool 0 12" "ToolHangFrame 0 12" "ToolHangFrameGrip 0 12"; do echo "$n $t $z $e"; done; done; done < "$1" |
xargs -P "$3" -L 1 bash -c 'F=pjl/fixes/open_cabinet-F02; $F/../open_cabinet-F01/py.sh "$2" sim/.exports/robocasa-8471065f52d0 $F/low_grasps.py "$0/$1_$4_$3.json" "$4" "$3" "$5" "$6" > "$0/$1_$4_$3.txt" 2>&1' "$2"
python3 $F/low_grasps.py --table "$1" "$2" > "$2/table.md"; cat "$2/table.md"
