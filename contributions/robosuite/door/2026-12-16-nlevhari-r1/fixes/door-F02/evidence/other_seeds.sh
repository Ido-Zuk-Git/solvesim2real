set -eu
F=pjl/fixes/door-F02
R=$F/runs
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export TMPDIR="$PWD/$R/tmp" MUJOCO_GL=disabled PYTHONHASHSEED=0
for seed in 1 2; do
    for side in base fixed; do
        run=$R/cost/seed$seed/0/$side
        export PYTHONPATH=$(python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["export"])' "$run/run.json")
        tag=old
        if [ "$side" = fixed ]; then tag=selected; fi
        CAP=6G python3 -B sim/tools/execution.py "$PY" "$E/probe.py" "$run" "$tag" 1,4,16 > "$R/check-$tag-$seed.txt"
        grep '^{' "$R/check-$tag-$seed.txt" > "$E/check-$tag-$seed.jsonl"
    done
done
