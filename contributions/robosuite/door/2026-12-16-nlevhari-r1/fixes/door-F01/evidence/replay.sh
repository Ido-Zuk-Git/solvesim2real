set -eu
F=pjl/fixes/door-F01
C=pjl/cases/door-R01
E=$F/evidence
R=$F/runs
RUN="python3 -B sim/tools/run.py"
VIDEO="python3 -B sim/tools/video.py"
PY="$($RUN --python)"
CAPRUN="python3 -B sim/tools/execution.py"
for seed in 0 1 2; do
  $RUN --base "$C/base.diff" --diff "$F/fix.diff" --seed "$seed" --out "$R/fixed$seed" > "$R/fixed$seed.log" 2>&1
done
$RUN --base "$F/current.diff" --seed 0 --out "$R/current" > "$R/current.log" 2>&1
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/measure.py" "$E/metrics.json" "$C/runs/as_is" "$C/runs/base1" "$C/runs/base2" "$R/fixed0" "$R/fixed1" "$R/fixed2" "$R/current" > "$E/summary.txt"
cat "$E/summary.txt"
FIXROOT=$(python3 -B -c "import json;print(json.load(open('$R/fixed0/run.json'))['export'])")
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/hardware.py" > "$E/hardware.txt"
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/interface.py" > "$E/interface.txt"
MUJOCO_GL=disabled CAP=6G MALLOC_ARENA_MAX=2 PYTHONPATH="$FIXROOT" $CAPRUN "$PY" "$E/ablate.py" > "$E/ablate.txt" 2>"$R/ablate.log"
python3 -B "$E/diagnostics.py" > "$E/diagnostics.md"
$VIDEO "$C/runs/as_is" "$R/fixed0" --out "$E/key.mp4" --cam handle --t0 1.3 --t1 5.5 --slow 1.5 --labels "as is" "fixed" > "$R/video.log" 2>&1
wc -c "$E/key.mp4"
$CAPRUN ffmpeg -v error -i "$E/key.mp4" -f null -
