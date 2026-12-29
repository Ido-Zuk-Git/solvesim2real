#!/bin/bash
# stage2.sh FIXDIR CASEDIR: logged runs of the key seeds with the fix, their measurements, the video and the interaction runs
F=$1; C=$2; export PJL_SLOTS=2 PJL_CAP_SIM=4G; RUN="python3 sim/tools/run.py"; PY=$($RUN --python)
$RUN --seed 2 --out $F/runs/fixed --base $C/base.diff --diff $F/fix.diff > $F/runs/fixed.txt 2>&1 &
$RUN --seed 0 --out $F/runs/fixed_s0 --base $C/base.diff --diff $F/fix.diff > $F/runs/fixed_s0.txt 2>&1 & wait
for r in fixed fixed_s0; do CAP=2G pjl/capped.sh $PY $C/evidence/door_pull.py $F/evidence/pull_$r.csv $F/runs/$r; done
X=$(python3 -c "import json;print(json.load(open('$F/runs/fixed/run.json'))['export'])")
PYTHONPATH=$X MUJOCO_GL=disabled CAP=3G pjl/capped.sh $PY -W ignore $C/evidence/check_model.py $F/evidence/doors_fixed.jsonl 0 1 2 3 4 5 9 10 12 15 2>&1 | grep CHECK &
python3 sim/tools/video.py $C/runs/as_is $F/runs/fixed --out $F/evidence/key.mp4 --cam wide --t0 2.4 --t1 4.4 --slow 2 --labels "as is" "fixed" & wait
export PJL_CAP_SIM=3G
$RUN --seed 2 --no-log --out $F/runs/current_s2 --base $F/current.diff > /dev/null 2>&1 &
$RUN --seed 0 --no-log --out $F/runs/current_s0 --base $F/current.diff > /dev/null 2>&1 & wait
ls -la $F/evidence
