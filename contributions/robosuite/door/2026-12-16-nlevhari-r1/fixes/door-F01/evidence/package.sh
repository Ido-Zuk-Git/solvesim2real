set -eu
F=pjl/fixes/door-F01
U=pjl/fixes/runs/upstream
C=pjl/cases/door-R01
R=$F/runs
PIN=5ce6643f3092639d08f7b0f90ed1c6a84f50552c
git -C "$U" diff "$PIN" HEAD > "$R/branch.diff"
python3 -B sim/tools/run.py --clone "$R/sim" --base "$C/base.diff"
git -C "$R/sim" apply --index "$PWD/$R/branch.diff"
git -C "$R/sim" add -A
git -C "$R/sim" diff --cached pjl-base > "$F/fix.diff"
git -C "$R/sim" diff --cached pjl-pinned > "$F/current.diff"
cmp "$R/branch.diff" "$F/fix.diff"
cmp "$F/current.diff" "$F/fix.diff"
