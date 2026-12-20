set -eu
F=pjl/fixes/door-F02
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export MUJOCO_GL=disabled CAP=6G
for label in fixed0 base0; do
    export PYTHONPATH=$(python3 -B -c "import json;print(json.load(open('$F/runs/$label/run.json'))['export'])"):$PWD/pjl/fixes/door-F01/runs/deps
    for variant in locked unlocked; do
        python3 -B sim/tools/execution.py "$PY" "$E/randomize.py" "$label" "$variant"
    done
    python3 -B sim/tools/execution.py "$PY" "$E/release_grip.py" "$label" > "$E/grip-$label.jsonl"
    python3 -B sim/tools/execution.py "$PY" "$E/restart.py" "$label"
done
