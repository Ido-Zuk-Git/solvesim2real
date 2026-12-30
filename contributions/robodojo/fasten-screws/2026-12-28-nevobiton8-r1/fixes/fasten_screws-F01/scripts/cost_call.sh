#!/bin/bash
# cost_call.sh OUT [FIX.diff]   the run-time measurement (alone on the machine; the same call resumes). Seeds of replay and replay_4_envs: scripts/cost_env.py, layouts 3, 4, 47 first.
# --warmup 0: exports, SDFs and kernels of both sides were loaded by the runs before; a cold first pair would only be one value more
cd "$(dirname "$0")/../../../.."; F=pjl/fixes/fasten_screws-F01; B=pjl/cases/fasten_screws-R01; O=$1; D=${2:-$F/fix.diff}; export PJL_SLOTS=1; E=$F/scripts/cost_env.py
exec python3 pjl/cost.py --out $O --warmup 0 --fix $D \
 --env "replay=python3 $E replay {seed} {out} {fix}" \
 --env "replay_4_envs=python3 $E multi {seed} {out} {fix}" \
 --env "own_controller=sim/tools/run.py --no-log --max-actions 500 --base $B/base.diff --seed {seed} --out {out} {fix}" \
 --env "insert_key=python3 $E insert_key {seed} {out} {fix}"
