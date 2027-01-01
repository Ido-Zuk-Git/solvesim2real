#!/usr/bin/env bash
# hold_objects.sh OUTDIR TREES_DIR [JOBS]: hold_objects.py on RoboCasa objects. TREES_DIR holds the robosuite trees asis, fix, kp30000, m892 and robocasa_f01 (F01's branch).
# Thin categories: 4 models each, library and F01 masses; the others: 2 models each. kp30000 and m892 (fix + PR 892): thin categories with F01's masses.
E=pjl/fixes/coffee_setup_mug-F02/evidence; O=$1; T=$2; J=${3:-3}; mkdir -p "$O"
thin="fork knife spoon spatula scissors ladle whisk tongs peeler pizza_cutter kebab_skewer straw wooden_spoon dish_brush"; other="mug cup can apple sponge chocolate bar carrot wine egg bread banana"
{ for o in $thin; do for s in 0 1 2 3; do for c in lib f01; do for t in asis fix; do echo "$t $c $o $s"; done; done; for t in kp30000 m892; do echo "$t f01 $o $s"; done; done; done
  for o in $other; do for s in 0 1; do for c in lib f01; do for t in asis fix; do echo "$t $c $o $s"; done; done; done; done
} | while read -r t c o s; do [ -s "$O/${t}_${c}_${o}_$s.json" ] || echo "$t $c $o $s"; done | O=$O T=$T E=$E xargs -P "$J" -L 1 bash -c 'f=$O/$0_$1_$2_$3; c=lib; [ $1 = lib ] || c=$T/robocasa_f01; bash $E/py2.sh $T/$0 $c $E/hold_objects.py $f.json $2 $3 > $f.log 2>&1 || echo "FAILED $f: $(tail -1 $f.log)"'
echo done
