set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
cp "$H/confirm.py" "$R/confirm.py"

if [[ ${1:-} != probes ]]; then
    # The new test is run against the rejected export before the revised checkout.
    export PYTHONPATH="$(get_export rejected)"
    if run_probe -m pytest -q --import-mode=importlib -p no:cacheprovider \
        "$U/tests/test_robots/test_panda.py::test_panda_torque_rate_at_reenable" > "$R/rejected.regression.log" 2>&1; then
        echo 'Expected the regression to expose the rejected limiter' >&2
        exit 1
    fi
    rg -q 'assert command\[350, 1\] > limits\[1\]' "$R/rejected.regression.log"
    export PYTHONPATH="$U"
    for test in 'test_panda_drive[normal]' 'test_panda_drive[resume]' 'test_panda_drive[mass]' \
        test_panda_torque_rate_at_reenable test_panda_inertias; do
        CAP=6G run_probe -m pytest -q --import-mode=importlib -p no:cacheprovider \
            "$U/tests/test_robots/test_panda.py::$test" > "$R/revised.$test.log" 2>&1
    done
    unset PYTHONPATH
fi

if [[ ! -f "$R/revised/run.json" ]]; then
    run_scene --base "$C/base.diff" --diff "$F/fix.diff" --seed 0 --out "$R/revised" > "$R/revised.run.log" 2>&1
fi
export PYTHONPATH="$(get_export revised)"
for mode in pause continuous; do
    if [[ ! -s "$R/revised.$mode.json" ]]; then
        run_probe "$R/confirm.py" revised "$mode" > "$R/revised.$mode.json" 2> "$R/revised.$mode.log"
    fi
done
for sign in 1 -1; do
    CAP=6G run_probe "$E/priority.py" "$sign" > "$R/priority.$sign.json" 2> "$R/priority.$sign.log"
done
python3 -B -c 'import json, sys; print(json.dumps([json.load(open(p)) for p in sys.argv[1:]], indent=2))' \
    "$R/priority.1.json" "$R/priority.-1.json" > "$R/priority.json"
for task in plain resume mass mass_const mass_live; do
    run_probe "$F/evidence/transitions.py" "$task" > "$R/revised.$task.json" 2> "$R/revised.$task.log"
done
run_probe "$F/evidence/perturb.py" > "$R/revised.inertia.json" 2> "$R/revised.inertia.log"
for step in 5 35; do
    run_probe "$F/evidence/hold.py" "$step"
done > "$R/revised.hold.txt" 2> "$R/revised.hold.log"
unset PYTHONPATH
