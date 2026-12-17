set -eu
F=pjl/fixes/door-F02
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export MUJOCO_GL=disabled CAP=6G
for label in fixed0 base0; do
    folder=$F/runs/$label
    export PYTHONPATH=$(python3 -B -c "import json;print(json.load(open('$folder/run.json'))['export'])")
    python3 -B sim/tools/execution.py "$PY" "$E/support.py" "$folder" > "$E/support-$label.txt"
    python3 -B sim/tools/execution.py "$PY" "$E/iiwa.py" "$folder" Locked-IIWA refine > "$E/iiwa-$label.jsonl"
done
