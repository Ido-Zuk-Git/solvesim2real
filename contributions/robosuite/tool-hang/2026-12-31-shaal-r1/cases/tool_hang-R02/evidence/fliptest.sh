# fliptest.sh CASEDIR OUT: the middle third of both variants, all 30 pairs, four harmless changes
C=$1; export PJL_TMP=${PJL_TMP:-$PWD/$C/runs/exports}; R="python3 sim/tools/run.py"
python3 pjl/flip.py --out $2 --base $C/base.diff --fix $C/demo.diff --harmless $C/evidence/damp_up.diff --harmless $C/evidence/damp_dn.diff --harmless $C/evidence/dens_up.diff --harmless $C/evidence/dens_dn.diff --scene "demo=$R@2,3,7,9,14,15,17,21,25,26,32,35,37,38,43" --scene "sampled=$R --variant sampled@1,4,5,11,12,15,16,22,23,27,32,35,37,41,42" --all --jobs 2
