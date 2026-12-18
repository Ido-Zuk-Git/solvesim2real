set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
cp "$H/confirm.py" "$R/confirm.py"
git -C "$U" diff 5ce6643f3092639d08f7b0f90ed1c6a84f50552c b1e3662c > "$R/rejected.diff"
run_scene --base "$C/base.diff" --diff "$R/rejected.diff" --seed 0 --no-log --out "$R/rejected" > "$R/rejected.run.log" 2>&1
export PYTHONPATH="$(get_export rejected)"
rg -q 'def limit_arm_torques' "$PYTHONPATH/robosuite/utils/control_utils.py"
for mode in pause continuous; do
    run_probe "$R/confirm.py" rejected "$mode" > "$R/rejected.$mode.json" 2> "$R/rejected.$mode.log"
done
python3 -B -c 'import json, sys; r=json.load(open(sys.argv[1])); assert round(r["rate"], 2) == 1085.37; print(r["rate"])' "$R/rejected.pause.json"
