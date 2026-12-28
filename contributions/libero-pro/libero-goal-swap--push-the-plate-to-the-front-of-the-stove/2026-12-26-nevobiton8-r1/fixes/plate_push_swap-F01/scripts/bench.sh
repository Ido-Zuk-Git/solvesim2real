#!/usr/bin/env bash
# bench.sh BASE_REPO FIX_REPO OUTDIR : bench.py on both
PY=$(python3 sim/tools/run.py --python); D=$(dirname "$0"); export MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1; mkdir -p "$3"
$PY $D/bench.py "$1" --out $3/bench_base.json; echo; $PY $D/bench.py "$2" --out $3/bench_fix.json
