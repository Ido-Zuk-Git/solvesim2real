#!/bin/bash
# mk_version.sh OUT.json: a version file whose companion is the head of the fix branch, and its runnable export (sim/.exports/robocasa-<c12>)
set -e
C=$(git -C pjl/fixes/runs/robocasa rev-parse pjl/open_cabinet-F01); D=sim/.exports/robocasa-${C:0:12}
if [ ! -e "$D/.pjl_export_complete" ] || [ "$(cat $D/.pjl_export_complete)" != "$C" ]; then pjl/fixes/open_cabinet-F01/mk_tree.sh "$D" "$C"; rm -f "$D/.pjl_export_complete"; echo "$C" > "$D/.pjl_export_complete"; fi
python3 - "$1" "$C" <<'P'
import json, sys
v = json.load(open("sim/version.json")); v["companions"][0]["commit"] = sys.argv[2]; json.dump(v, open(sys.argv[1], "w"), indent=1)
P
echo "$C"
