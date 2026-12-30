#!/bin/bash
# go3.sh: 2 mm margin with and without 192 iterations: more free starts (seeds 32-35), push sweep
W=<workspace>; B=$W/pjl/cases/fasten_screws-R01/runs/bench; cd $W; export PJL_SLOTS=2
V=as_shipped,f_iter192,g2,m2,a_cpu
A=$W/sim/exports/00c3d9aa9e475fac/Assets/Object/RoboDojo
gen() { (source pjl/scout/runs/r01/usdenv.sh; cd $B; ONLY=$V SEED=$1 $W/sim/env-c178b386181a/bin/python make_scenes.py $A/Geometry/factory_bolt/00000/object.usdz $A/Rigid/factory_nut/00000/object.usdz $B/$2 $3 >/dev/null 2>$B/make$2.err); }
gen 1 up24c; for s in 31 32 33 34 35; do gen $s s${s}c 240; done
{ for s in 32 33; do echo "s${s}c m2 m2 --T 2"; done; for s in 31 32 33; do echo "s${s}c g2 g2 --T 2"; done
  for p in 40 160; do echo "up24c g2 push${p}_g2 --T 1 --push $p"; done
  for p in 5 10 20 80 160 320 640; do echo "up24c m2 push${p}_m2 --T 1 --push $p"; done
  for s in 34 35; do for v in m2 f_iter192 as_shipped a_cpu g2; do echo "s${s}c $v $v --T 2"; done; done
} | xargs -P 2 -L1 bash -c '$0/run.sh "$@" > $0/$1_$3.out 2>&1' $B
echo done > $B/DONE3
