set -eu
source pjl/fixes/pickplace-F01/evidence/env.sh
run(){ python3 sim/tools/run.py "$@"; }
if [[ $1 = log ]]; then
  run --seed 552 --out $r/fixed --base $c/base.diff --diff $f/fix.diff
  run --seed 552 --out $r/current --base $f/current.diff
  run --seed 3 --out $r/three --base $c/base.diff --diff $f/fix.diff
  pjl/capped.sh $py $c/evidence/check.py $c/runs/as_is $r/fixed $r/current $r/three $e/check.txt
  pjl/capped.sh $py $e/inspect_runs.py >$e/inspection.txt
elif [[ $1 = scene ]]; then
  for i in $(seq $2 $3); do
    for s in 0 1 2 3 552 4 5 6 7 8; do
      run --seed $s --out $r/b-$i-$s --no-log --base $c/base.diff
      run --seed $s --out $r/f-$i-$s --no-log --base $c/base.diff --diff $f/fix.diff
    done
  done
else
  for i in $(seq $2 $3); do
    for side in b f; do
      pjl/capped.sh $py $e/spread.py $r/$side-1-552 $1 $4 | tail -1 >$r/$1-$4-$i-$side.json
    done
  done
fi
