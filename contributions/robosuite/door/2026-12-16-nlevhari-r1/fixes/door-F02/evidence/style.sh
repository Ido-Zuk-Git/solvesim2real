set -eu
F=pjl/fixes/door-F02
R=$F/runs
PY=$(python3 -B sim/tools/run.py --python)
export PYTHONPATH="$PWD/pjl/fixes/door-F01/runs/deps"
export HOME="$PWD/$R/tmp"
for side in before after; do
    src=$R/pristine
    if [ "$side" = after ]; then src=pjl/fixes/runs/upstream; fi
    for args in "flake8 -j1 $src --count --select=E9,F63,F7,F82 --show-source --statistics" \
                "flake8 -j1 $src --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics" \
                "black --workers 1 --check $src" "isort --check-only --settings-path $src $src"; do
        out="$R/$side.${args%% *}"
        if [[ $args == *exit-zero* ]]; then out="$out.warnings"; fi
        echo "$args" > "$out"
        status=0
        python3 -B sim/tools/execution.py "$PY" -m $args >> "$out" 2>&1 || status=$?
        tail -4 "$out"
        echo "$side $args returned $status"
    done
done
