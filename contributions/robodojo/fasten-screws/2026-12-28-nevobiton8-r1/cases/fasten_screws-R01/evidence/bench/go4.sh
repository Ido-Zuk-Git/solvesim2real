#!/bin/bash
# go4.sh: which iteration count does the shipped nut get?  16 set by hand against as shipped (compare the csv files); 32 = the count the asset asks for in the wrong place
W=<workspace>; B=$W/pjl/cases/fasten_screws-R01/runs/bench; cd $W; export PJL_SLOTS=2
A=$W/sim/exports/00c3d9aa9e475fac/Assets/Object/RoboDojo
for s in 31 32 33; do (source pjl/scout/runs/r01/usdenv.sh; cd $B; ONLY=f_iter16,f_iter32 SEED=$s $W/sim/env-c178b386181a/bin/python make_scenes.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $B/s${s}d 240 >/dev/null 2>$B/make${s}d.err); done
for v in "s31d f_iter16" "s31d f_iter32" "s32d f_iter32" "s33d f_iter32"; do echo $v; done | xargs -P 1 -L1 bash -c '$0/run.sh $1 $2 $2 --T 2 > $0/$1_$2.out 2>&1' $B
echo done > $B/DONE4
