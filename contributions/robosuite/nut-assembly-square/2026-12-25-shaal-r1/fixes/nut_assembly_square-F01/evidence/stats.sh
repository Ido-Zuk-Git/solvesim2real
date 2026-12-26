#!/bin/bash
# stats.sh OUTDIR EXPORT [JOBS] : envs.py with several torsional coefficients, Panda, 16 random grasps each
E=$(dirname "$0"); export E OUT=$1 X=$2; mkdir -p "$OUT"
one() { rm -f "$OUT/$1.jsonl"; bash $E/on.sh $X $E/envs.py $1 Panda 0-15 --tors 0.3,0.05,0.02,0.01,0.005,0.001 --out "$OUT/$1.jsonl" >"$OUT/$1.log" 2>&1 || { echo "FAIL $1"; tail -3 "$OUT/$1.log"; }; }
export -f one
printf '%s\n' PickPlaceBread PickPlaceCereal PickPlaceMilk PickPlaceCan NutAssemblyRound NutAssemblySquare | xargs -P ${3:-1} -L 1 bash -c 'one "$@"' _
