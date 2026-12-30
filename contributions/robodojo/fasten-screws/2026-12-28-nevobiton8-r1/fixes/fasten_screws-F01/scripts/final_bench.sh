#!/bin/bash
# final_bench.sh OUT_DIR   fresh seeds, everything at 16 iterations: shipped, the fix's shapes with the nut's own 50 g (un-engaged) and with 250 g (engaged, as in the scene)
S=$(cd "$(dirname "$0")" && pwd); export O=$1 S; mkdir -p $O; G='"bolt":"sdf","rb":256,"mb":0.002,"mn":0.002,"rn":256'
export V="\"shipped\":{},\"fix50g\":{$G},\"fix\":{$G,\"mass\":0.25}"
r(){ n=$1; j="{$V,\"_scene\":{\"iters\":16,$3}}"; $S/bench.sh $O $n $2 $4 "$j" "${@:5}" 2>&1 | grep "##\|RESULT\|PhysX" > $O/$n.out; }; export -f r
printf '%s\n' "free601 601 '\"push\":[]' 144" "free602 602 '\"push\":[]' 144" "drop603 603 '\"gap\":0.01,\"push\":[]' 144" "push604 604 '\"push\":[20,40,80,160,320]' 1" \
 "hand605 605 '\"push\":[1010,1020,1040,1080,1160,1320]' 1 --ramp" "screw606 606 '\"push\":[-300]' 1 --T 3.2" | xargs -P 2 -d '\n' -I{} bash -c 'r {}'
for t in "hand605_64it 605 1040,1080,1160,1320 --ramp" "push604_64it 604 40,80,160,320"; do set -- $t      # the fix while a tool pushes hard: 250 g and 64 iterations
  $S/bench.sh $O $1 $2 1 "{\"fix\":{$G,\"mass\":0.25},\"_scene\":{\"iters\":64,\"push\":[$3]}}" $4 2>&1 | grep "##\|RESULT\|PhysX" > $O/$1.out; done
cat $O/*.out > $O/all.txt; echo DONE >> $O/all.txt
