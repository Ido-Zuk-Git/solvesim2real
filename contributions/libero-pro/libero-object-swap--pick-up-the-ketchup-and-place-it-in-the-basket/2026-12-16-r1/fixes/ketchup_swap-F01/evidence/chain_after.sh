#!/usr/bin/env bash
# After the cost runs: interactions (new current version), FR3-armature sensitivity, key video.
cd <workspace>
F=pjl/fixes/ketchup_swap-F01; C=pjl/cases/ketchup_swap-R01; PY=sim/env-5ce6643f3092/bin/python
python3 sim/tools/run.py --seed 0 --out $F/runs/current --base $F/current.diff --no-log > $F/runs/current.out 2>&1
python3 sim/tools/run.py --seed 0 --out $F/runs/sens_fr3 --base $C/base.diff --diff $F/runs/sens_fr3_armature.diff > $F/runs/sens_fr3.out 2>&1
mkdir -p $F/evidence/sens_fr3
flock <tmp>/slot_0.lock env CAP=3G pjl/capped.sh $PY $C/evidence/analyze.py $C/runs/as_is $F/runs/sens_fr3 $F/evidence/sens_fr3 > $F/runs/sens_fr3_analyze.out 2>&1
rm -rf $F/runs/sens_fr3/log
python3 sim/tools/video.py $C/runs/as_is $F/runs/fixed --out $F/evidence/key.mp4 --cam wide --t0 3.8 --t1 8.6 --labels "as is" "fixed" > $F/runs/video.out 2>&1
echo chain-done
