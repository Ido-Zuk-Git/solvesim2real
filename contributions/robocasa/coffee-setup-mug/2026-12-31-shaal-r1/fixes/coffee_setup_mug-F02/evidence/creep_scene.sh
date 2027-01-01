#!/usr/bin/env bash
# creep_scene.sh OUTDIR PR892_DIFF [VERSIONS]: logged runs of the scene, seeds 20 21 23 24 25 27, as is, with the fix, with the fix and PR 892 (base.diff of the case), for creep_scene.py
O=$1; D892=$2; F=pjl/fixes/coffee_setup_mug-F02; B=pjl/cases/coffee_setup_mug-R02/base.diff; mkdir -p "$O"
one() { d=(); [ "$2" = fix ] && d=(--diff "$F/fix.diff"); [ "$2" = m892 ] && d=(--diff "$D892"); python3 sim/tools/run.py --seed "$1" --out "$O/$2_$1" --base "$B" "${d[@]}" > "$O/$2_$1.txt" 2>&1 || echo "FAILED $2 $1: $(tail -1 "$O/$2_$1.txt")"; }
export -f one; export O D892 F B
for s in 20 21 23 24 25 27; do for v in ${3:-asis fix m892}; do echo "$s $v"; done; done | xargs -P 4 -L 1 bash -c 'one $0 $1'
