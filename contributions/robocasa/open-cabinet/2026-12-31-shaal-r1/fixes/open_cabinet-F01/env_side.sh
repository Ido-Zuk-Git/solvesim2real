#!/bin/bash
# env_side.sh without|with OUTDIR NAME SEED STEPS [SPLIT] [ROBOT]: env_rollout.py on the pinned robocasa or on the fix branch's (runs/tree.txt)
F=pjl/fixes/open_cabinet-F01; T=$([ "$1" = with ] && cat $F/runs/tree.txt || echo sim/.exports/robocasa-8471065f52d0); shift
exec $F/py.sh sim/.exports/robosuite-5ce6643f3092-pinned-nodiff $T $F/env_rollout.py "$@"
