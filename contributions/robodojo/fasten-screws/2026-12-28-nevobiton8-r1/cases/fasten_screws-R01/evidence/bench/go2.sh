#!/bin/bash
# go2.sh: which GPU setting, if any, holds free AND pushed nuts?  other margins, 1 ms step, CPU with the same settings; then the push from 5 to 640 N
W=<workspace>; B=$W/pjl/cases/fasten_screws-R01/runs/bench; cd $W; export PJL_SLOTS=2
V=as_shipped,f_iter192,g_margin1mm,h_iter192_margin1mm,a_cpu,m2,m3,m5,it255,cpu_all,j_cpu_margin1mm
A=$W/sim/exports/00c3d9aa9e475fac/Assets/Object/RoboDojo
gen() { (source pjl/scout/runs/r01/usdenv.sh; cd $B; ONLY=$V SEED=$1 $W/sim/env-c178b386181a/bin/python make_scenes.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $B/$2 $3 >/dev/null 2>$B/make$2.err); }
gen 1 up24b; gen 31 s31b 240
{ for v in m2 m3 m5 it255 cpu_all j_cpu_margin1mm; do echo "up24b $v push40_$v --T 1 --push 40"; done
  for v in f_iter192 h_iter192_margin1mm; do echo "up24b $v push40_1ms_$v --T 1 --push 40 --dt 0.001"; done
  for v in m2 m3 m5 cpu_all; do echo "s31b $v $v --T 2"; done
  for p in 5 10 20 80 160 320 640; do for v in a_cpu as_shipped f_iter192 h_iter192_margin1mm; do echo "up24b $v push${p}_$v --T 1 --push $p"; done; done
} | xargs -P 2 -L1 bash -c '$0/run.sh "$@" > $0/$1_$3.out 2>&1' $B
echo done > $B/DONE2
