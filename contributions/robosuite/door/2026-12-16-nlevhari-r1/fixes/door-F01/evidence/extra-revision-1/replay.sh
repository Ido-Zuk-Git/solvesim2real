set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
unset PYTHONPATH
for seed in 1 2; do
    if [[ ! -f "$R/fixed$seed/run.json" ]]; then
        run_scene --base "$C/base.diff" --diff "$F/fix.diff" --seed "$seed" --out "$R/fixed$seed" > "$R/fixed$seed.log" 2>&1
    fi
done
if [[ ! -f "$R/current/run.json" ]]; then
    run_scene --base "$F/current.diff" --seed 0 --out "$R/current" > "$R/current.log" 2>&1
fi
export PYTHONPATH="$(get_export current)"
if [[ ! -s "$R/current.pause.json" ]]; then
    run_probe "$R/confirm.py" current pause > "$R/current.pause.json" 2> "$R/current.pause.log"
fi
unset PYTHONPATH
if [[ ! -s "$R/metrics.json" ]]; then
    run_probe "$F/evidence/measure.py" "$R/metrics.json" "$C/runs/as_is" "$C/runs/base1" "$C/runs/base2" \
        "$R/revised" "$R/fixed1" "$R/fixed2" "$R/current" > "$R/metrics.txt" 2> "$R/metrics.log"
fi
MUJOCO_GL=egl python3 -B sim/tools/video.py "$C/runs/as_is" "$R/revised" --out "$R/key.mp4" --cam handle --t0 1.3 --t1 5.5 \
    --slow 1.5 --labels 'as is' fixed > "$R/video.log" 2>&1
python3 -B sim/tools/execution.py ffmpeg -v error -i "$R/key.mp4" -f null -
wc -c "$R/key.mp4"
