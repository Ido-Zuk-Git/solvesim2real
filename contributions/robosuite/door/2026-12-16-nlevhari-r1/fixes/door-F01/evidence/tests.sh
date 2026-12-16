set -u
U=${2:-pjl/fixes/runs/upstream}
R=pjl/fixes/door-F01/runs
PY=$(python3 -B sim/tools/run.py --python)
export PYTHONPATH="$PWD/$U:$PWD/$R/deps"
export PYTEST_ADDOPTS="-v --tb=short $U"
export PYOPENGL_PLATFORM=egl MUJOCO_GL=egl NUMBA_DISABLE_JIT=1 PYNPUT_BACKEND=dummy
export HOME="$PWD/$R/tmp" PYTHONHASHSEED=0
export MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=131072
for cmd in "flake8 -j1 $U --count --select=E9,F63,F7,F82 --show-source --statistics" "flake8 -j1 $U --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics" "black --workers 1 --check $U" "isort --check-only --settings-path $U $U" "pytest"; do
    if [[ $cmd == pytest && ${STYLE_ONLY:-} ]]; then continue; fi
    file="$R/$1.${cmd%% *}.$(echo "$cmd" | wc -w).log"
    echo "$cmd" > "$file"
    CAP=6G python3 -B sim/tools/execution.py "$PY" -m $cmd >> "$file" 2>&1
    echo "$cmd returned $?"
    tail -6 "$file"
done
