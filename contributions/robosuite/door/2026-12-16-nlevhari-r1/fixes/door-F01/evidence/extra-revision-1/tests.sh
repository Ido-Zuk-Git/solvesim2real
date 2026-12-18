set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
export PYTHONPATH="$F/runs/deps"
run_probe -m flake8 -j1 "$U" --count --select=E9,F63,F7,F82 --show-source --statistics > "$R/flake8.log" 2>&1
for tool in black isort; do
    if [[ $tool = black ]]; then
        args=(--workers 1 --check --config "$U/pyproject.toml")
    else
        args=(--check-only --settings-path "$U")
    fi
    run_probe -m "$tool" "${args[@]}" "$U/robosuite/utils/control_utils.py" "$U/tests/test_robots/test_panda.py" \
        > "$R/$tool.changed.log" 2>&1
    status=0
    run_probe -m "$tool" "${args[@]}" "$U" > "$R/$tool.full.log" 2>&1 || status=$?
    if [[ $status -ne 0 ]]; then
        rg -q 'robosuite/models/grippers/suction_gripper.py' "$R/$tool.full.log"
        test "$(rg -c 'would reformat |ERROR:' "$R/$tool.full.log")" -eq 1
    fi
done
unset PYTHONPATH
if [[ ${1:-} = full ]]; then
    python3 -B "$F/evidence/pytest_rss.py" "$U" -p no:cacheprovider > "$R/full.pytest.log" 2>&1
    tail -5 "$R/full.pytest.log"
fi
