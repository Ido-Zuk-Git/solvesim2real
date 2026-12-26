#!/bin/bash
# mkdiffs.sh OUTDIR : writes the demo correction and every variant diff. Twisting friction set to: nut, pads, square peg.
set -e
C=pjl/cases/nut_assembly_square-R01; OUT=$1; S=$C/runs/sim; mkdir -p "$OUT"
[ -d $S ] || python3 sim/tools/run.py --clone $S --base $C/base.diff
A=$S/robosuite/models/assets
mk() { # name nut pad peg
  git -C $S reset -q --hard pjl-base
  N=$2 perl -pi -e 's/friction="0.95 0.3 /friction="0.95 $ENV{N} /' $A/objects/square-nut.xml
  N=$3 perl -pi -e 's/friction = "2 0.05 /friction = "2 $ENV{N} /' $A/grippers/panda_gripper.xml
  N=$4 perl -0pi -e 's/(<body name="peg1".*?friction="1 )0.005 /$1$ENV{N} /s' $A/arenas/pegs_arena.xml
  git -C $S add -A; git -C $S diff --cached pjl-base > "$OUT/$1.diff"; git -C $S reset -q --hard pjl-base
}
mk demo 0.005 0.005 0.005
mk harmless_up 0.315 0.0525 0.005
mk harmless_down 0.285 0.0475 0.005
mk nut_only 0.005 0.05 0.005          # P1 corrected, P2 left
mk pads_only 0.3 0.005 0.005          # P2 corrected, P1 left
mk keep_pad 0.005 0.3 0.005           # 0.3 m kept only where the pads hold the nut
mk keep_peg 0.005 0.005 0.3           # 0.3 m kept only where the nut meets the peg
for v in 0 0.002 0.01 0.02 0.05 0.1; do mk tw_$v $v $v 0.005; done
