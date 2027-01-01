#!/bin/bash
# memory.sh TREE_ASIS TREE_FIX OUTDIR: peak memory of one episode (NutAssemblySquare, seed 0), 12 times per side, order alternating
D=$(dirname "$0"); mkdir -p "$3"
for i in $(seq 1 12); do
 if (( i % 2 )); then o="asis fix"; else o="fix asis"; fi
 for l in $o; do t=$1; [ $l = fix ] && t=$2; bash $D/py.sh $t $D/grasp_env.py NutAssemblySquare Panda 0 $3/${l}_$i.json >/dev/null 2>&1; done
done
python3 - "$3" <<'P'
import glob,json,statistics as s,sys
for l in ("asis","fix"):
    v=sorted(round(json.load(open(f))["peak_rss_mb"]) for f in glob.glob(f"{sys.argv[1]}/{l}_*.json")); print(l,"median",s.median(v),"MB, sorted",v)
P
