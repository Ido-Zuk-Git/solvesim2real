set -eu
F=pjl/fixes/door-F02
R=$F/runs
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export TMPDIR="$PWD/$R/tmp" MUJOCO_GL=disabled PYTHONHASHSEED=0
for tag in "${@}"; do
    run="$R/fixed0"
    if [ "$tag" != selected ]; then run="pjl/cases/door-R02/runs/corrected"; fi
    if [ "$tag" = old ]; then run="$R/base0"; fi
    export PYTHONPATH="$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["export"])' "$run/run.json")"
    CAP=6G python3 -B sim/tools/execution.py "$PY" "$E/probe.py" "$run" "$tag" "${STEPS:-1,2,4,8,16}" > "$R/probe-$tag-${STEPS:-main}.txt"
    grep '^{' "$R/probe-$tag-${STEPS:-main}.txt" > "$E/probe-$tag-${STEPS:-main}.jsonl"
done
