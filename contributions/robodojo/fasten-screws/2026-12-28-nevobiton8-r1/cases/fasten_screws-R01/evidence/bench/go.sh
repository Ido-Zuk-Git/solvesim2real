#!/bin/bash
# go.sh: free nut on bolt: the three settings alone, in pairs, together; CPU. 240 random starts per seed, 2 s; then upright nuts pushed down with 40 N for 1 s
W=<workspace>; B=$W/pjl/cases/fasten_screws-R01/runs/bench; cd $W; export PJL_SLOTS=2
V=as_shipped,f_iter192,g_margin1mm,p_part1,h_iter192_margin1mm,fp_iter192_part1,gp_margin1mm_part1,k_all_gpu,a_cpu
A=$W/sim/exports/00c3d9aa9e475fac/Assets/Object/RoboDojo
for s in 31 32 33; do (source pjl/scout/runs/r01/usdenv.sh; cd $B; ONLY=$V SEED=$s $W/sim/env-c178b386181a/bin/python make_scenes.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $B/s$s 240 >/dev/null 2>$B/make$s.err); done
(source pjl/scout/runs/r01/usdenv.sh; cd $B; ONLY=$V $W/sim/env-c178b386181a/bin/python make_scenes.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $B/up24 >/dev/null 2>$B/makeup.err)
L=${V//,/ }
{ for v in $L; do echo "s31 $v $v --T 2"; done; for v in $L; do echo "up24 $v push40_$v --T 1 --push 40"; done; for s in 32 33; do for v in $L; do echo "s$s $v $v --T 2"; done; done; } | xargs -P 2 -L1 bash -c '$0/run.sh "$@" > $0/$1_$3.out 2>&1' $B
echo done > $B/DONE
