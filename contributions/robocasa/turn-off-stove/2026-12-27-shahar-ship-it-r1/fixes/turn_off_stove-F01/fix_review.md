# Fix review turn_off_stove-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | One automatic condition ("knob" in the joint's name) in the class that loads every fixture: all 600 knob joints of the fixture models get the values and no fixture geom with sliding friction above 2 is left; three kitchens the Corrector did not run differ only on knobs; without a knob, Lift and Door are bit-identical in the Corrector's runs (not repeated by me) | runs/review/myload_fix.log, runs/review/checks.log (SearingMeat, TurnOffMicrowave, SlideToasterOvenRack), evidence/envs.md |
| F2 | yes | My run: pass, +0.3 % (98 % interval -0.2 to +4.0 %, limit 5 %) over 4 environments; the scene alone stays open at +4.0 %, but it is -1.7 % per simulated second and +0.7 % in the 20 pairs of equal length, so the cost is mostly longer episodes, not slower steps; peak memory within noise | runs/review/cost/cost.md; evidence/cost_steps.py on runs/review/cost |
| F3 | yes | The cause is placeholder numbers in downloaded, git-ignored model files; the larger-friction rule and the soft dry friction are documented MuJoCo behaviour, so the common loading code is the deepest level a pull request can reach; no global default is changed | fix.md level; robocasa/models/fixtures/fixture.py; runs/review/myload_as.json |
| F4 | yes | Key measurement reproduced (friction / normal force at most 2.0 instead of 100, knob ends at 70.4 deg); dry friction holds (breakaway 0.755 N m for 0.75) and coasting falls from 31.2 to 0.5 deg; tests unchanged; key.mp4 comes from a run with the same state hash as the fix. Known side effect, stated in the PR text: 9 small dials can no longer be turned by the Panda hand, because their old frictionloss of 0.75 N m is no longer hidden by the glue | runs/review/grip_fixed.json, slip_fixed.json, compare.json, joint.json, suite.log, knobs_fix.json; evidence/leftovers.json |
| F5 | yes | 20 added lines, one method and one call, no option; each of the three values has a measured need (without solimpfriction a light knob turns at 21 deg/s at half its dry friction, without the armature it coasts 31 deg, without the friction change it stays glued) | runs/review/joint.json; evidence/knobs.txt (nosolimp) |

## outcome
approve
returned before: no

## checks_run
```bash
# E = evidence/, R = runs/review/ of this fix; run from the workspace root in bash; PY as in SCENE.md (not included)
git -C pjl/fixes/runs/robocasa merge-base pjl/turn_off_stove-F01 8471065f52d088a0070d310c0d6ed599d099089e   # the pinned commit; fix.diff equals the branch's change; current.diff equals fix.diff
python3 sim/tools/run.py --upstream   # neither repository has moved
bash R/key.sh   # key run with base.diff + fix.diff and with current.diff: same hash a0f542a83cee, 70.45 deg; as is 17.93 deg; grip, slip, compare equal the Corrector's apart from paths; no earlier approved case to check
bash R/suite.sh 8471065f52d088a0070d310c0d6ed599d099089e pjl/turn_off_stove-F01   # E/suite.sh with --sample 30: 3 passed, 3 failed, 1 error on both sides, changed none, 6 of 6 rerun tests agree; the fix has no test of its own
pjl/fixes/runs/lint/bin/black --check <fixture.py of the branch>   # 22.10.0: unchanged
$PY R/myload.py EXPORT OUT.json   # every fixture model, as is and with the fix: 600 knob joints corrected, no friction above 2 left
bash R/checks.sh   # three other kitchens: compiled models differ only on knobs; every knob holds at half its dry friction (at most 0.014 deg in 0.5 s) and turns at 1.3 times it; no solver warnings
                   # also: joint.py identical to E/joint.json; good_grip.py on 4 seeds as in fix.md (3 of 4 succeed); seeds 7 44 50 57: 4 succeed as is, 2 with the fix
                   # TurnOffStove with the GR1 robot did not start (as is and with the fix): its controller WHOLE_BODY_MINK_IK is not available in this environment
$PY E/knobs.py EXPORT R/knobs_fix.json stoves toaster_ovens   # 75 of 75 models equal the Corrector's values
bash R/cost.sh   # pass +0.3 % (-0.2 to +4.0 %), 98 runs; open: scene (+4.0 %)
python3 E/cost_steps.py R/cost   # scene: -1.7 % per simulated second; +0.7 % in the 20 pairs of equal length
ffmpeg: frames of E/key.mp4 and E/good_grip.mp4   # as is the hand holds the knob, fixed it slides off; the square grip reaches the knob and turns it
# not re-run: all 90 seeds of E/results.md (4 sampled), the as-is, demo and nosolimp rows of E/knobs.txt, E/envs.sh, E/leftovers.py
# wording, for the human before SEND: the PR text says friction 100 is on "all knob collision geoms of the stoves and stovetops"; two oven knobs of Stove001 (Knob001, Knob002) already have the default friction, so "nearly all" is exact
```
