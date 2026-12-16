set -eu
F=pjl/fixes/door-F01
R=$F/runs
E=$F/evidence
PY=$(python3 -B sim/tools/run.py --python)
export MUJOCO_GL=disabled
for side in first/fixed0 fixed0; do
  path="$R/$side"
  export PYTHONPATH="$(python3 -B -c "import json;print(json.load(open('$path/run.json'))['export'])")"
  python3 -B sim/tools/execution.py "$PY" "$E/perturb.py" > "$path/inertia.log"
  for task in plain resume mass mass_const mass_live; do
    python3 -B sim/tools/execution.py "$PY" "$E/transitions.py" "$task" > "$path/$task.log"
  done
done
for begin in 5 35; do
  python3 -B sim/tools/execution.py "$PY" "$E/hold.py" "$begin"
done > "$E/hold.txt"
unset PYTHONPATH
python3 -B "$E/transitions_report.py" > "$E/transitions.txt"
