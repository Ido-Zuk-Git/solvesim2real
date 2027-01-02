P="python3 pjl/flip.py --jobs 4"
SC=(--scene "slide_rack=python3 sim/tools/run.py@0,1,2,7,12" --scene "target=python3 sim/tools/run.py --split target@1,5,6,11,18")
PU=(); for n in links links_res links_kp2 links_res_kp2 full_kp05; do PU+=(--push $n=pjl/cases/slide_rack-R02/runs/diffs/$n.diff); done
$P --out pjl/cases/slide_rack-R02/runs/push_cur --base pjl/cases/slide_rack-R02/base.diff "${PU[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/push_cur.log 2>&1
$P --out pjl/cases/slide_rack-R02/runs/push_878 --base pjl/scout/runs/r02/diffs/base878.diff "${PU[@]}" "${SC[@]}" > pjl/cases/slide_rack-R02/runs/push_878.log 2>&1
python3 sim/tools/run.py --seed 1 --out pjl/cases/slide_rack-R02/runs/s1_878 --base pjl/scout/runs/r02/diffs/base878.diff > pjl/cases/slide_rack-R02/runs/s1_878.log 2>&1
python3 sim/tools/run.py --seed 1 --out pjl/cases/slide_rack-R02/runs/as_is --base pjl/cases/slide_rack-R02/base.diff > pjl/cases/slide_rack-R02/runs/as_is.log 2>&1
