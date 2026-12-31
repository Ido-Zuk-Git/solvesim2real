# probes.sh SEEDS NAME...: Scout's 120 Hz probe with each candidate correction, one simulator at a time
S=$1; shift; C=pjl/cases/giftbow-R01/runs
for n in "$@"; do python3 pjl/scout/runs/r01/job.py $C/diffs/$n.diff pjl/scout/runs/r01/probe.py $C/probe_$n $S > $C/logs/probe_$n.log 2>&1; echo "$n exit $? $(date +%T)"; done
