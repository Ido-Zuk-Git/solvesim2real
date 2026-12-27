# rerun.sh OUT FIXDIR CASEDIR: every measurement of fix.md except tests and cost, one run after the other; results in OUT. From the workspace root.
O=$1; F=$2; C=$3; S=$F/evidence/scripts; D=$F/evidence/diffs; CS=$C/evidence/scripts; RUN="python3 sim/tools/run.py"; PY=$($RUN --python)
B="--base $C/base.diff"; mkdir -p $O/key $O/try
for s in 23 24 28; do
  $RUN --seed $s --out $O/key/as_is_$s $B; $RUN --seed $s --out $O/key/fixed_$s $B --diff $F/fix.diff
  $RUN --seed $s --out $O/key/current_$s --base $F/current.diff; $RUN --seed $s --out $O/key/both_$s $B --diff $D/both.diff
done
$PY $CS/simfoot.py $O/key/*_2? > $O/sim_delay.txt; $PY $CS/hold.py $O/key/*_2? > $O/hold.txt
$PY $CS/measure.py $O/key/as_is_28 $O/key/fixed_28 $O/measure.json > $O/measure.txt; $PY $S/side.py $O/key > $O/side.txt
for v in kp1000 ramp02 native with_pr878_pr888; do for s in 24 28; do $RUN --seed $s --out $O/try/${v}_$s $B --diff $D/$v.diff; done; done
$PY $CS/simfoot.py $O/try/*_2? > $O/ablation.txt; $PY $CS/hold.py $O/try/*_2? >> $O/ablation.txt
H="--harmless $C/evidence/diffs/damp105.diff --harmless $C/evidence/diffs/damp95.diff --all"
python3 pjl/flip.py --out $O/flips $B --fix $F/fix.diff $H --seeds 20-39 --scene "demo=$RUN"
python3 pjl/flip.py --out $O/flips10 $B --fix $F/fix.diff $H --seeds 10-19 --scene "demo=$RUN"
python3 pjl/flip.py --out $O/flips0 $B --fix $F/fix.diff $H --seeds 0-9 --scene "demo=$RUN" --scene "fresh=$RUN --variant fresh"
python3 pjl/flip.py --out $O/push $B --push fix=$F/fix.diff --push both=$D/both.diff --seeds 0-59 --scene "demo=$RUN"
python3 pjl/flip.py --out $O/push_delay $B --push no_delay=$D/no_delay.diff --seeds 20-39 --scene "demo=$RUN"
ex(){ python3 -c "import json,sys;print(json.load(open(sys.argv[1]+'/run.json'))['export'])" $1; }
A=$(ex $O/key/as_is_24); X=$(ex $O/key/fixed_24); N=$(ex $O/try/native_24)
for e in $A $X $N; do $PY $S/reset_open.py $e; done > $O/reset_open.txt
for m in "" own; do for e in $A $X; do echo "== $e"; $PY $S/playback.py $e sim/demos/robomimic_can_ph/demo_v15.hdf5 23,24,28,20,27,0,1,2,3,4 $m; done; done > $O/playback.txt
for e in $A $X; do echo "== $e"; PYTHONPATH=$e $PY $S/grip_force.py $e; done > $O/grip_force.txt
for e in $A $X; do echo "== $e"; PYTHONPATH=$e $PY $S/handover.py $e; done > $O/handover.txt
bash $S/survey_all.sh $A $X $O/survey $PY > $O/survey.txt
