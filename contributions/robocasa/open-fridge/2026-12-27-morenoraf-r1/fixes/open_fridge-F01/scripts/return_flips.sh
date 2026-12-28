#!/bin/bash
# return_flips.sh FIXDIR CASEDIR OUT: all 80 episodes, as is, with the fix, with the strong seal and the harmless changes (PJL_SLOTS runs at once)
F=$1; C=$2; O=$3; export PJL_CAP_SIM=3G; FR="french=python3 sim/tools/run.py --variant french"; H="--harmless $C/evidence/harmless_up5.diff --harmless $C/evidence/harmless_down5.diff"
python3 pjl/flip.py --out $O/flips_single --base $C/base.diff --fix $F/fix.diff $H --seeds 0-49 --all
python3 pjl/flip.py --out $O/flips_french --base $C/base.diff --fix $F/fix.diff $H --seeds 0-29 --all --scene "$FR"
python3 pjl/flip.py --out $O/strong_single --base $C/base.diff --seeds 0-49 --push strong=$F/evidence/strong_seal.diff
python3 pjl/flip.py --out $O/strong_french --base $C/base.diff --seeds 0-29 --push strong=$F/evidence/strong_seal.diff --scene "$FR"
