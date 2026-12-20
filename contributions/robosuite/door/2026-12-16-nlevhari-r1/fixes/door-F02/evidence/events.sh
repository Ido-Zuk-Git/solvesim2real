set -eu
F=pjl/fixes/door-F02
R=$F/runs
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export MUJOCO_GL=disabled PYTHONHASHSEED=0
for run in base0 fixed0; do
    export PYTHONPATH=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["export"])' "$R/$run/run.json")
    python3 -B sim/tools/execution.py "$PY" "$E/events.py" "$run"
    python3 -B sim/tools/execution.py "$PY" "$E/free.py" "$R/$run" "$E/free-$run.json"
done
