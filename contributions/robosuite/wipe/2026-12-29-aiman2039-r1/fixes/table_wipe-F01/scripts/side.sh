#!/bin/sh
# side.sh EXPORT_WITHOUT EXPORT_WITH without|with PY <env_run.py arguments>: one rollout on the chosen export
case "$3" in with) x="$2";; without) x="$1";; *) exit 2;; esac
py="$4"; shift 4
exec env PYTHONHASHSEED=0 NUMBA_CACHE_DIR="$(pwd)/sim/.numba/f01" PYTHONPATH="$x" CAP=4G pjl/capped.sh "$py" "$(dirname "$0")/env_run.py" "$@"
