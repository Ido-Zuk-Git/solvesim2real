SC=(--scene "slide_rack=python3 sim/tools/run.py@3,4,5,9,10,16,17,20,23,26,33,36,37,40,42" --scene "target=python3 sim/tools/run.py --split target@0,2,7,8,14,15,19,22,25,29")
H=(--harmless pjl/cases/slide_rack-R02/runs/diffs/up.diff --harmless pjl/cases/slide_rack-R02/runs/diffs/down.diff)
B878=pjl/scout/runs/r02/diffs/base878.diff
F="python3 pjl/flip.py --jobs 4"
$F --out pjl/cases/slide_rack-R02/runs/flips --base pjl/cases/slide_rack-R02/base.diff --fix pjl/cases/slide_rack-R02/demo.diff "${H[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/flips.log 2>&1
$F --out pjl/cases/slide_rack-R02/runs/flips_res --base pjl/cases/slide_rack-R02/base.diff --fix pjl/cases/slide_rack-R02/runs/diffs/links_res.diff "${H[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/flips_res.log 2>&1
$F --out pjl/cases/slide_rack-R02/runs/flips878 --base $B878 --fix pjl/cases/slide_rack-R02/demo.diff "${H[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/flips878.log 2>&1
$F --out pjl/cases/slide_rack-R02/runs/flips878_res --base $B878 --fix pjl/cases/slide_rack-R02/runs/diffs/links_res.diff "${H[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/flips878_res.log 2>&1
