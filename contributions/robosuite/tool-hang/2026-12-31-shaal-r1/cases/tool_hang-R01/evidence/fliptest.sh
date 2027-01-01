# fliptest.sh OUTDIR BASE.diff [CASE_DIR]: the middle-third flip test of demo.diff on another base or controller, a half per start variant in parallel
C=$(dirname "$0")/..; O=$1; B=$2; K=${3:+--case-dir $3}; export PJL_TMP=${PJL_TMP:-$PWD/$C/runs/exports}
A="--base $B --fix $C/demo.diff --harmless $C/evidence/harmless_up.diff --harmless $C/evidence/harmless_down.diff --all --jobs 1"
D="demo=python3 sim/tools/run.py $K@2,3,7,9,14,15,17,21,25,26,32,35,37,38,43"
S="sampled=python3 sim/tools/run.py $K --variant sampled@1,4,5,11,12,15,16,22,23,27,32,35,37,41,42"
mkdir -p $O
python3 pjl/flip.py --out $O/half_demo $A --scene "$D" > $O/half_demo.txt 2>&1 &
python3 pjl/flip.py --out $O/half_sampled $A --scene "$S" > $O/half_sampled.txt 2>&1 &
wait
python3 pjl/flip.py --out $O/pooled $A --scene "$D" --scene "$S"
