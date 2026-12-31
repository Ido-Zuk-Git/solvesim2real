# replays.sh NAME DIFF|none: all 162 recorded bow grasps from 1 and 2 actions before closing, with one correction
C=pjl/cases/giftbow-R01/runs; n=$1; rm -f $C/replay/$n.jsonl
python3 pjl/scout/runs/r01/job.py $2 $C/scripts/replay2.py $C/raw lead/prestudy/closings.json $C/replay/$n.jsonl 120 ${STARTS:-1,2} bow ${LIMIT:-1000} > $C/logs/replay_$n.log 2>&1
[ -s $C/replay/$n.jsonl ] || { echo "replay $n FAILED: no grasps, see $C/logs/replay_$n.log"; exit 1; }
echo "replay $n exit $? $(wc -l < $C/replay/$n.jsonl) $(date +%T)"
