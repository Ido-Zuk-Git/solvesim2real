set -eu
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
CAP=6G PYTHONPATH="$F/evidence" run_probe -c 'from hardware import C, case, compare, validate; from pathlib import Path; import sys; compare(C / "runs/as_is"); revised = Path(sys.argv[1]); validate(case.read_model(revised)); compare(revised)' \
    "$R/revised" > "$R/hardware.raw.txt" 2> "$R/hardware.log"
# The run label is the only field expected to change.
sed -E 's@^.*(fixed0|revised) excitation@Panda fit excitation@' "$R/hardware.raw.txt" > "$R/hardware.txt"
sed -E 's@^.*(fixed0|revised) excitation@Panda fit excitation@' "$F/evidence/hardware.txt" > "$R/hardware.expected.txt"
cmp "$R/hardware.expected.txt" "$R/hardware.txt"
