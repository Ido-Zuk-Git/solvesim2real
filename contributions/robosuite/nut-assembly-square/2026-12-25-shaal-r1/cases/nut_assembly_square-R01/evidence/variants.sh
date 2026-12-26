#!/bin/bash
# variants.sh OUTDIR DIFFDIR [JOBS] : seeds 0-19 of both placements for every variant diff, no log
C=pjl/cases/nut_assembly_square-R01; OUT=$1; D=$2; J=${3:-1}
one() { d="$2/$4/$5-$6"; [ -f "$d/run.json" ] || python3 sim/tools/run.py --placement $5 --seed $6 --out "$d" --base $1/base.diff --diff "$3/$4.diff" --no-log >/dev/null || echo "FAIL $d"; }
export -f one
for v in nut_only pads_only keep_pad keep_peg tw_0 tw_0.002 tw_0.01 tw_0.02 tw_0.05 tw_0.1; do
  for p in demo reset; do for s in $(seq 0 19); do echo "$C $OUT $D $v $p $s"; done; done
done | xargs -P $J -L 1 bash -c 'one "$@"' _
