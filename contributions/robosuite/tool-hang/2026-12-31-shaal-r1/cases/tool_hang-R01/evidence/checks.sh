# checks.sh OUTDIR: a rod of half the weight (a tube) instead of a solid one; the corrected version at a 1 ms instead of a 2 ms step
C=$(dirname "$0")/..; O=$1; export PJL_TMP=${PJL_TMP:-$PWD/$C/runs/exports}; mkdir -p $O
D="demo=python3 sim/tools/run.py@2,3,7,9,14,15,17,21,25,26,32,35,37,38,43"; S="sampled=python3 sim/tools/run.py --variant sampled@1,4,5,11,12,15,16,22,23,27,32,35,37,41,42"
python3 pjl/flip.py --out $O/hollow --base $C/base.diff --push hollow=$C/evidence/hollow_rod.diff --scene "$D" --scene "$S" --jobs 1 > $O/hollow.txt 2>&1 &
python3 pjl/flip.py --out $O/dt --base $C/demo.diff --push dt_1ms=$C/evidence/dt_1ms.diff --scene "$D" --scene "$S" --jobs 1 > $O/dt.txt 2>&1 &
wait; grep -hE "^as is|^\| (hollow|dt)" $O/hollow.txt $O/dt.txt
