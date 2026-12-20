set -eu
F=pjl/fixes/door-F02
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export MUJOCO_GL=disabled CAP=6G
for side in base fixed; do
    run=$F/runs/cost/Locked-IIWA/0/$side/run.json
    export PYTHONPATH=$(python3 -B -c "import json;print(json.load(open('$run'))['export'])")
    python3 -B sim/tools/execution.py "$PY" "$E/iiwa_step.py" "$run" > "$E/iiwa-step-$side.jsonl"
done
