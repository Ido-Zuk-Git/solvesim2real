set -eu
F=pjl/fixes/door-F02
R=$F/runs
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export TMPDIR="$PWD/$R/tmp" MUJOCO_GL=disabled PYTHONHASHSEED=0
for side in base fixed; do
    run=$R/cost/Unlocked-Panda/0/$side
    export PYTHONPATH=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["export"])' "$run/run.json")
    CAP=6G python3 -B sim/tools/execution.py "$PY" "$E/unlocked.py" "$run/run.json" > "$R/free-$side.txt"
    grep '^{' "$R/free-$side.txt" > "$E/free-$side.jsonl"
done
