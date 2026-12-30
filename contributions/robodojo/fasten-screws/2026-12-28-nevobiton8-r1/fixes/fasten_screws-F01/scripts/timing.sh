#!/bin/bash
# timing.sh OUT_DIR SEED ACTIONS DIFF|none...   replay, the first ACTIONS control steps, one run at a time: ms per control step
cd "$(dirname "$0")/../../../.."; C=pjl/cases/fasten_screws-R01; O=$1; s=$2; n=$3; shift 3; mkdir -p $O; export PJL_SLOTS=1
for d in "$@"; do b=$(basename $d .diff); $C/replay/replay.py --seed $s --no-log --max-actions $n --out $O/$b-$s --base $C/base.diff $([ $d = none ] || echo --diff $d) >/dev/null 2>$O/$b-$s.err
python3 -c "import json;r=json.load(open('$O/$b-$s/run.json'));t=r['timing'];n=r['scene_metrics']['control_steps'];print('$b',$s,'steps',n,'ms/step',round(1e3*t['episode_s']/n,1),'ready',t['ready_s'],'wall',r['wall_s'],'peak',r['peak_rss_mb'],len(r['physx_errors']))" | tee -a $O/times.txt; done; echo DONE >> $O/times.txt
