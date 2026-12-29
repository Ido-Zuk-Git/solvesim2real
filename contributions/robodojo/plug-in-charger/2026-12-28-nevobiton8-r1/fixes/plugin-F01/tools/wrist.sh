#!/usr/bin/env bash
# wrist.sh OUTDIR SEND.diff [ASSETS_VERSION.json]: largest joint lag in 150 steps of demonstration 0 of two tasks that turn the wrist
# (the Reviewer's runner, runs/review/rv_run.py, copied to tools/)
export PJL_VERSION=${3:-$PWD/pjl/fixes/plugin-F01/tools/version.assets.json} PJL_TMP=$PWD/pjl/fixes/plugin-F01/runs/exports
for t in insert_key play_Xylophone; do python3 $(dirname "$0")/rv_run.py --task $t --companion-diff $2 --out $1/$t-send; done
