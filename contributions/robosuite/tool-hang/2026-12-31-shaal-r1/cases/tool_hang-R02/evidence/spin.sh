# spin.sh CASEDIR RUN_AS_IS RUN_CORRECTED OUTDIR: the free spin with each run's own export
PY=$(python3 sim/tools/run.py --python); i=0
for r in $2 $3; do n=$([ $i = 0 ] && echo as_is || echo corrected); i=1; X=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]+'/run.json'))['export'])" $r)
MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$X $PY $1/evidence/spin.py $n $4/spin_$n.csv 2>/dev/null; done
