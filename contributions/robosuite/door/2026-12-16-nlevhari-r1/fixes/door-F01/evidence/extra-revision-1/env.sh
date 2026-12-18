F=pjl/fixes/door-F01
C=pjl/cases/door-R01
U=pjl/fixes/runs/upstream
R=$F/runs/extra-revision-1
E=$F/evidence/extra-revision-1
H=$F/runs/review/final
PY=sim/env-5ce6643f3092/bin/python
mkdir -p "$R/tmp"
# The exported trees have no .git. Stop git apply from discovering the outer workspace repository.
export GIT_CEILING_DIRECTORIES="$PWD/sim/exports"
export HOME="$PWD/$R/tmp" TMPDIR="$PWD/$R/tmp" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
export MUJOCO_GL=disabled MALLOC_ARENA_MAX=2 PJL_SLOTS=1
get_export() {
    python3 -B -c 'import json, sys; from pathlib import Path; p=Path(json.load(open(sys.argv[1]))["export"]); p.relative_to(Path.cwd()); print(p)' "$R/$1/run.json"
}
run_probe() {
    python3 -B sim/tools/execution.py "$PY" "$@"
}
run_scene() {
    python3 -B sim/tools/run.py "$@"
}
