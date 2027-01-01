A="slide_rack=python3 sim/tools/run.py@"; B="target=python3 sim/tools/run.py --split target@"
S2=3,4,5,9,10,16,17,20,23,26,33,36,37,40,42; T2=0,2,7,8,14,15,19,22,25,29; S1=0,1,2,7,12,14,15,19,24,25,29,31,32,35,41; T1=1,5,6,11,13,18,21,24,26,28
D=pjl/cases/slide_rack-R02/runs/diffs; F="python3 pjl/flip.py --jobs 4"
$F --out pjl/cases/slide_rack-R02/runs/gain878 --base pjl/scout/runs/r02/diffs/base878.diff --push full_kp036=$D/full_kp036.diff --push full_kp068=$D/full_kp068.diff --scene "$A$S2" --scene "$B$T2" > pjl/cases/slide_rack-R02/runs/gain878.log 2>&1
$F --out pjl/cases/slide_rack-R02/runs/gain_cur --base pjl/cases/slide_rack-R02/base.diff --push full_kp041=$D/full_kp041.diff --scene "$A$S2" --scene "$B$T2" > pjl/cases/slide_rack-R02/runs/gain_cur.log 2>&1
$F --all --out pjl/cases/slide_rack-R02/runs/flips_pooled --base pjl/cases/slide_rack-R02/base.diff --fix pjl/cases/slide_rack-R02/demo.diff --harmless $D/up.diff --harmless $D/down.diff --scene "$A$S2,$S1" --scene "$B$T2,$T1" > pjl/cases/slide_rack-R02/runs/flips_pooled.log 2>&1
