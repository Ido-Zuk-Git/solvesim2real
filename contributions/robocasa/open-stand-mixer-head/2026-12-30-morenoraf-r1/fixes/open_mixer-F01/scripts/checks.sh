#!/bin/bash
# checks.sh OUTDIR FIX.diff VERSION_FIX.json PATH_WITHOUT PATH_STANDIN PATH_FIX: equivalence, held control, transitions, other environments; 4 at once
O=$1; D=$(dirname "$0"); PY=$(python3 sim/tools/run.py --python); mkdir -p $O/eq $O/envs $O/tr
export CAP=3G MUJOCO_GL=disabled OMP_NUM_THREADS=1
{
for s in $(seq 20 29); do echo "PJL_VERSION=$3 python3 sim/tools/run.py --seed $s --out $O/eq/target_$s --base none --no-log >/dev/null 2>&1"; done
for s in $(seq 35 44); do echo "PJL_VERSION=$3 python3 sim/tools/run.py --variant pretrain --seed $s --out $O/eq/pretrain_$s --base none --no-log >/dev/null 2>&1"; done
for st in 1:20 3:20 4:20 7:20 9:20 10:20 6:5 6:10 6:50; do echo "PYTHONPATH=$6 python3 $D/slotrun.py $O/tr/$st.txt $PY -W ignore $D/transitions.py $O/tr/$st.json ${st/:/ }"; done
for e in CloseStandMixerHead PickPlaceCounterToStandMixer MixCakeFrosting MakeCheesecakeFilling OpenStandMixerHead OpenDrawer OpenElectricKettleLid TurnOnSinkFaucet "Lift --plain" "Door --plain"; do for s in 0 1; do for v in without standin fix; do
 case $v in without) p=$4;; standin) p=$5;; fix) p=$6;; esac
 echo "python3 $D/slotrun.py '$O/envs/${e%% *}_${s}_$v.txt' $PY -W ignore $D/env_run.py --env $e --seed $s --side with --without $4 --with $p"; done; done; done
} > $O/jobs.txt
xargs -P 4 -d '\n' -I{} bash -c '{}' < $O/jobs.txt
