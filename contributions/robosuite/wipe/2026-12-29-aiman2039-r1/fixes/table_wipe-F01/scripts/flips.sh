#!/bin/bash
# flips.sh RUNDIR EVIDENCEDIR FIX.diff: the flip tests and pushes of fix.md (finished runs are kept, so it resumes)
set -e
R=$1; EV=$2; X=$3; C=pjl/cases/table_wipe-R01; D=$C/evidence/diffs; RUN=sim/tools/run.py
mkdir -p $R/diffs $EV
P=2,3,9,12,16,22,27,30,33,35; T=7,11,12,18,19,21,24,25,27,28
JP=0,5,10,15,17,18,19,20,21,23; JT=0,3,8,10,13,14,15,17,20,23
H="--harmless $D/harmless_up.diff --harmless $D/harmless_down.diff"
for m in 0.2 0.3; do sed "s/\[0.39, /[$m, /" $D/mu_0.39.diff > $R/diffs/mu_$m.diff; done
flip() { n=$1; shift; python3 pjl/flip.py --out $R/$n "$@"; }
flip flips --base $C/base.diff --fix $X $H --all --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
flip flips_last --base $C/base.diff --fix $X $H --all --scene "scene=$RUN@$JP" --scene "two_lines=$RUN --variant two_lines@$JT"
flip flips_paces --base $C/base.diff --fix $X $H --all --scene "press4_move10=$RUN --case-dir $C/evidence/paces/p04_10@$P" --scene "press5_move12=$RUN --case-dir $C/evidence/paces/p05_12@$P" --scene "press6_move30=$RUN --case-dir $C/evidence/paces/p06_30@$P"
flip flips_pr878 --base $D/pr878.diff --fix $X $H --all --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
flip push_force6 --base $C/base.diff --push fix=$X --scene "force6=$RUN --case-dir $C/evidence/paces/force6@$P"
flip push_value --base $C/base.diff --push mu020=$R/diffs/mu_0.2.diff --push fix=$X --push mu030=$R/diffs/mu_0.3.diff --push mu039=$D/mu_0.39.diff --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
for f in flips flips_last flips_paces flips_pr878; do cp $R/$f/flips.md $EV/$f.md; done
for f in push_force6 push_value; do cp $R/$f/pushes.md $EV/$f.md; done
