#!/usr/bin/env bash
# Interleaved end-to-end timing of full-length grasp-and-hold episodes (return point 1). Run from the workspace root.
# usage: time_settings.sh OUTDIR REPS "CFG1" "CFG2" ...
#   CFG = "name side [grasp_time.py args...]", side A = as-is export, F = fixed export (before the return), X = export given by $EX, or an export path
#   e.g. "ppcan_A A --env PickPlaceCan --steps 1000"  "ppcan_1e3 F --env PickPlaceCan --steps 1000 --set GRASP_IMPRATIO=1000"
# Every repetition runs every CFG once, in the given order. One process per run, one at a time (rule 6).
set -u
OUT=$1; REPS=$2; shift 2; mkdir -p "$OUT"; CFGS=("$@")
PY=$(python3 pjl/run.py --python); G=pjl/fixes/cube_lifting-F01/scripts/grasp_time.py
EA=${EA:?set EA to your folder like robosuite-5ce6643f3092-pinned-nodiff}
EF=${EF:?set EF to your folder like robosuite-5ce6643f3092-pinned-df2f85d3da480b18}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MUJOCO_GL=disabled
for r in $(seq 1 "$REPS"); do
  for cfg in "${CFGS[@]}"; do
    read -r name side args <<< "$cfg"
    case $side in A) E=$EA;; F) E=$EF;; X) E=$EX;; *) E=$side;; esac
    PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E CAP=3G pjl/capped.sh $PY $G $args --out "$OUT/${name}_r${r}.json" > /dev/null 2>&1 \
      || echo "FAIL $name $r" >> "$OUT/failures.txt"
  done
done
echo done > "$OUT/DONE"
