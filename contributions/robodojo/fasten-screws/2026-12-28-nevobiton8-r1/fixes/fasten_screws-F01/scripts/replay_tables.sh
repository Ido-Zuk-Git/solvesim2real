#!/bin/bash
# replay_tables.sh   the tables of evidence/final_replays.md (fix runs: runs/final4, final4b; as-is runs: the first round's runs/final2, the Reviewer's runs/review/fresh, the case's runs/as_is), printed
cd "$(dirname "$0")/../../../.."; F=pjl/fixes/fasten_screws-F01; PY=$(ls sim/env-*/bin/python | head -1); T=$F/scripts/slip_table.py
echo "Slip = the nut goes at least 2 mm deeper than its turning explains within 0.2 s, on the bolt (scripts/slip_table.py). fastened = the benchmark's own count at the end of the recorded motion."
echo; echo "## Fresh layouts (39, 40, 41, 43, 44: not used in any design run of this round)"; echo
$PY $T "as shipped"=$F/runs/final2/r_asis-39,$F/runs/final2/r_asis-40,$F/runs/final2/r_asis-41,$F/runs/review/fresh/r_asis-43,$F/runs/review/fresh/r_asis-44 fix=$F/runs/final4/r_fix-39,$F/runs/final4b/r_fix-40,$F/runs/final4b/r_fix-41,$F/runs/final4b/r_fix-43,$F/runs/final4/r_fix-44
echo; echo "## Layouts used while the design was chosen (8, 36, 37, 38)"; echo
$PY $T "as shipped"=pjl/cases/fasten_screws-R01/runs/as_is,$F/runs/final2/r_asis-36,$F/runs/final2/r_asis-37,$F/runs/final2/r_asis-38 fix=$F/runs/final4/r_fix-8,$F/runs/final4/r_fix-36,$F/runs/final4/r_fix-37,$F/runs/final4b/r_fix-38
echo; echo "## The first round's fix (32/96 iterations) on the same layouts, for comparison"; echo
$PY $T "first round"=$F/runs/final2/r_key-8,$F/runs/final2/r_fix-36,$F/runs/final2/r_fix-37,$F/runs/final2/r_fix-38,$F/runs/final2/r_fix-39,$F/runs/final2/r_fix-40,$F/runs/final2/r_fix-41,$F/runs/review/fresh/r_fix-43,$F/runs/review/fresh/r_fix-44
