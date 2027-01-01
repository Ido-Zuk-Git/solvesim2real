# pooled.sh OUTDIR: demo.diff on the middle third pooled with the first third (on which the correction was settled)
C=$(dirname "$0")/..; O=$1; export PJL_TMP=${PJL_TMP:-$PWD/$C/runs/exports}; mkdir -p $O
A="--base $C/base.diff --fix $C/demo.diff --harmless $C/evidence/harmless_up.diff --harmless $C/evidence/harmless_down.diff --all --jobs 1"
D1=0,4,6,11,12,16,19,23,24,30,31,34,36,41,44; D2=2,3,7,9,14,15,17,21,25,26,32,35,37,38,43
S1=0,2,8,9,10,14,18,21,26,29,30,31,36,39,44; S2=1,4,5,11,12,15,16,22,23,27,32,35,37,41,42
python3 pjl/flip.py --out $O/first_demo $A --scene "demo=python3 sim/tools/run.py@$D1" > $O/first_demo.txt 2>&1 &
python3 pjl/flip.py --out $O/first_sampled $A --scene "sampled=python3 sim/tools/run.py --variant sampled@$S1" > $O/first_sampled.txt 2>&1 &
wait
python3 pjl/flip.py --out $O/pooled $A --scene "demo=python3 sim/tools/run.py@$D1,$D2" --scene "sampled=python3 sim/tools/run.py --variant sampled@$S1,$S2"
