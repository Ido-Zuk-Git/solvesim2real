set -eu
U=pjl/fixes/runs/upstream
R=pjl/fixes/door-F01/runs
export PYTHONPATH="$PWD/${1:-$U}:$PWD/$R/deps"
export MUJOCO_GL=disabled NUMBA_DISABLE_JIT=1 MALLOC_ARENA_MAX=2 
export PYTEST_ADDOPTS="-v --tb=short $U/tests/test_robots/test_panda.py"
CAP=6G python3 -B sim/tools/execution.py "$(python3 -B sim/tools/run.py --python)" -m pytest
