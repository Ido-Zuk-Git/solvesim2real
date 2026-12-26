#!/bin/bash
# mkgrip.sh OUTDIR : writes grip30.diff and grip70.diff, bases (cumulative from the pinned commit) in which the hand grips with 30 N or 70 N per
# finger and its two fingers are linked, as in the real Franka Hand. Not part of the correction: a test of the grip force only.
set -e
C=pjl/cases/nut_assembly_square-R01; OUT=$1; S=$C/runs/sim; mkdir -p "$OUT"
[ -d $S ] || python3 sim/tools/run.py --clone $S --base $C/base.diff
X=$S/robosuite/models/assets/grippers/panda_gripper.xml
for f in 30 70; do
  git -C $S reset -q --hard pjl-base
  F=$f perl -pi -e 's/kp="1000"/kp="10000"/; s/forcerange="-20 20"/forcerange="-$ENV{F} $ENV{F}"/; s/damping="100"/damping="200"/; s|^    </worldbody>|    </worldbody>\n    <equality>\n        <joint name="finger_coupling" joint1="finger_joint1" joint2="finger_joint2" polycoef="0 -1 0 0 0" solref="0.005 1" solimp="0.95 0.99 0.001"/>\n    </equality>|' $X
  git -C $S add -A; git -C $S diff --cached pjl-pinned > "$OUT/grip$f.diff"; git -C $S reset -q --hard pjl-base
done
