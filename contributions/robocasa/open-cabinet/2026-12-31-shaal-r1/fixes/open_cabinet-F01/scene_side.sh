#!/bin/bash
# scene_side.sh without|with OUTDIR SEED [pretrain]: scene_fixed_steps.py on the pinned robocasa or on the fix branch's
F=pjl/fixes/open_cabinet-F01; T=$([ "$1" = with ] && cat $F/runs/tree.txt || echo sim/.exports/robocasa-8471065f52d0); shift; mkdir -p "$1"
exec $F/py.sh sim/.exports/robosuite-5ce6643f3092-pinned-nodiff $T $F/scene_fixed_steps.py "$@"
