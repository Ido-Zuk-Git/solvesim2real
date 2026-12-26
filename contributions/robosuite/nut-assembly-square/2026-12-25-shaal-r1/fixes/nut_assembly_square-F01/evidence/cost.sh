#!/bin/bash
# cost.sh OUTDIR FIX.diff EXPORTS : pjl/cost.py on the scene and five environments. EXPORTS holds the exports as exp_without and exp_with
E=$(dirname "$0"); C=pjl/cases/nut_assembly_square-R01
args=(); for e in NutAssemblyRound PickPlaceCan PickPlaceMilk Lift Door; do args+=(--env "$e=bash $E/on.sh $3/exp_{side} $E/envs.py $e Panda {seed} --no-twist"); done
python3 pjl/cost.py --out "$1" --fix "$2" --env "scene=python3 sim/tools/run.py --no-log --base $C/base.diff --seed {seed} --out {out} {fix}" "${args[@]}"
