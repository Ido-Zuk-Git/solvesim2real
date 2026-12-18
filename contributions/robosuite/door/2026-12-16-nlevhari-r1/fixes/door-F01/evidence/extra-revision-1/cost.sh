set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
unset PYTHONPATH
if [[ ! -f "$R/base/run.json" ]]; then
    run_scene --base "$C/base.diff" --seed 0 --no-log --out "$R/base" > "$R/base.run.log" 2>&1
fi
python3 -B "$E/cost.py" "$@"
