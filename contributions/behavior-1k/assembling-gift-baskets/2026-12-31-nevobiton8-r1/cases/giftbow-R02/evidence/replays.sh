# replays.sh OUT.jsonl DIFF|none: all 162 recorded bow grasps from 1 and 2 actions before closing (round 01's script), 13 minutes
R=pjl/cases/giftbow-R01/runs; rm -f $1
python3 pjl/scout/runs/r01/job.py $2 $R/scripts/replay2.py $R/raw lead/prestudy/closings.json $1 120 1,2 bow 1000 > $1.log 2>&1; echo "replays exit $? $(wc -l < $1) $(date +%T)"
