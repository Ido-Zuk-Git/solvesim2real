#!/bin/bash
# integral.sh OUTFILE: seeds 0-9, as is and with diffs/full.diff, KI = 0 (control: must equal the flip-test runs) and 1; 6 at once
W=pjl/cases/two_arm_lift-R03; export W
A=$(python3 -c "import json;print(json.load(open('$W/runs/flips/sawyer/as_is/seed0_0/run.json'))['export'])")
F=$(python3 -c "import json;print(json.load(open('$W/runs/flips/sawyer/fix/seed0_0/run.json'))['export'])")
export A F MUJOCO_GL=disabled OMP_NUM_THREADS=1
for k in 0 1; do for v in A F; do for s in 0 1 2 3 4 5 6 7 8 9; do echo $v $s $k; done; done; done |
CAP=10G pjl/capped.sh xargs -P 6 -L 1 bash -c 'E=$A; [ $0 = F ] && E=$F; echo "$0 $(sim/env-5ce6643f3092/bin/python $W/evidence/integral.py $E $1 $2 2>/dev/null | tail -1)"' > "$1"
