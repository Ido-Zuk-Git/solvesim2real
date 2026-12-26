# Fix review nut_assembly_square-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Every contact geom with a torsional coefficient above sliding friction x bounding radius is corrected. My own survey (generated composite objects, a second robot in all environments, all loadable robots) finds none left; the values apply automatically and no global default changes. In 14 environment/robot pairs the Corrector did not run, trajectories are bit-identical without a wrong object and differ only with nuts or pick-place objects. | `runs/review/survey2_with.txt`, `runs/review/envs/`, fix.md `## generality` |
| F2 | yes | Pass in both measurements: +0.1 % (Corrector) and +0.0 %, interval -1.8 to +1.8 % (mine, with PickPlaceCereal and Stack/Sawyer added); nothing open; memory within noise. | `runs/review/cost/cost.md`, `runs/cost/cost.json` (same fix.diff sha256) |
| F3 | yes | The cause is the numbers in robosuite's own model files. MuJoCo 3.9.0 documents the coefficient as a length, the diameter of the contact patch, so the engine does what it is told. A cap in the simulator core would override users' models and leave up to 0.044 m on the nut. | fix.md `## level`; MuJoCo 3.9.0 doc/computation/index.rst, condim 4 |
| F4 | yes | Largest pad torque / friction ceiling falls from 3.00 to 0.99 (seed 4) and 5.69 to 0.68 (seed 7); results and scene metrics equal the demo correction's in all 22 episodes I re-ran; tests and style pass. The bread's unexplained 19 and 29 deg turns come from its edge hitting the bin wall during the lift, which the old value hid; they are not a drift in the grip. | `runs/review/key_numbers.md`, `runs/review/flipcmp.py`, `runs/review/suite.out`, `runs/review/bread3_14.txt` |
| F5 | yes | Only numbers change: one value everywhere, no knob, gate or code path, plus one short test that fails on the old models and guards against copying the number again. | fix.diff read line by line; `runs/newtest_as_is.txt` |

## outcome
approve
returned before: no

## checks_run
```bash
# run under bash; F=pjl/fixes/nut_assembly_square-F01; R=$F/runs/review
git -C pjl/fixes/runs/upstream merge-base pjl/nut_assembly_square-F01 5ce6643f3092   # the pinned commit; branch diff = fix.diff = current.diff (cmp)
python3 sim/tools/run.py --upstream   # moved: false
bash $R/rerun.sh   # suite.py --sample 30 --new <new test>: 61 tests rerun, 0 disagree; the 1 failure (GR1 whole-body IK) is on both sides
#   seeds 4 and 7: as is = baseline; fix.diff and current.diff give equal hashes (2e49e5ca..., d89eeb38...); key_numbers.md has the same numbers as the Corrector's
uvx black==22.10.0 --check, uvx isort==5.13.2 --check on the two Python files   # pass (Corrector's cache, --offline)
bash $F/evidence/on.sh $F/runs/exp_{without,with} $R/survey2.py   # 46 models: 17 with wrong or large values as is; with the fix only Spot's feet (0.02 m, limit 0.029 m)
#   not loadable here: GR1FixedLowerBody (mink missing); its only large value is in a default class that no geom uses
bash $F/evidence/on.sh $F/runs/exp_{without,with} $R/spin.py   # objects spun on the bin floor or table: braking 0.23 to 0.73 of the friction ceiling as is, 0.27 to 0.57 fixed
bash $R/envs2.sh   # 14 new pairs, seeds 5 and 6: 16 of 28 runs bit-identical, 12 differ, all with nuts or pick-place objects; 0 warnings
#   Kinova3 and UR5e runs show joint speeds of 100 to 1000 rad/s with and without the fix: not caused by it
bash $R/flipcheck.sh; python3 $R/flipcmp.py   # demo seeds 0-14, reset seeds 0-6: metrics equal the demo correction's in 22 of 22; results change at demo 4, 7, 12 and reset 0, as in the case
bash $F/evidence/on.sh $F/runs/exp_{with,without} $R/envs_trace2.py PickPlaceBread Panda {14,4}   # fixed: turns 29 and 19 deg in the first 0.2 s of the lift, then steady; as is: 0.1 deg
bash $F/evidence/on.sh $F/runs/exp_with $R/envs_trace3.py PickPlaceBread Panda {14,4}   # in those 0.2 s the bread's edge is pressed by a side wall of bin1 (1 to 8 N)
#   discarded: bread_*-0.3.txt, run on the fixed export, where --tors changes nothing
bash $R/cost.sh   # pass: run time +0.0 % (98 % interval -1.8 to +1.8 %, limit 5 %) over 4 environments, 24 runs
ffmpeg -ss 5.2 -i $F/evidence/key.mp4 -frames:v 1 $R/key_5.2.png   # labels "as is" and "fixed"; at 7.1 s the nut is level on the peg left, turned beside it right; $F/runs/fixed/run.json names fix.diff
# not run: grasps with the Jaco hand, hanging the tool in ToolHang (the Corrector names both as limits)
```
