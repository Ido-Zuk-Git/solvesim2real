set -eu
F=pjl/fixes/door-F02
R=$F/runs
C=pjl/cases/door-R02
E=$F/evidence
U=pjl/fixes/runs/upstream
RUN="python3 -B sim/tools/run.py"
PY=$($RUN --python)
export MUJOCO_GL=disabled TMPDIR="$PWD/$R/tmp"
TARGET="$U/tests/test_environments/test_door_inertia.py"
TEST_PATH="$TARGET" python3 -B "$E/suite.py" "$R/pristine" > "$R/focus.before" 2>&1 || tail -15 "$R/focus.before"
TEST_PATH="$TARGET" python3 -B "$E/suite.py" "$U" > "$R/focus.after" 2>&1 || { tail -40 "$R/focus.after"; exit 1; }
$RUN --base "$C/base.diff" --diff "$F/fix.diff" --seed 0 --out "$R/fixed0"
$RUN --base "$C/base.diff" --seed 0 --out "$R/base0"
$RUN --base "$F/current.diff" --seed 0 --out "$R/current"
for label in fixed0 current; do
    python3 -B sim/tools/execution.py "$PY" "$E/key.py" "$label"
done
cmp "$E/fixed0.json" "$E/current.json"
MUJOCO_GL=egl python3 -B sim/tools/video.py "$C/runs/as_is" "$R/fixed0" --out "$E/key.mp4" --cam handle --t0 8.5 --t1 8.9 --slow 10 --labels "as is" "fixed"
