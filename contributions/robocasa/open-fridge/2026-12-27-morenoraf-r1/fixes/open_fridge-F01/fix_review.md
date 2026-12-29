# Fix review open_fridge-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | All 131 outer doors of the 50 models are covered automatically by the joint name RoboCasa itself relies on, nothing outside the refrigerator changes, and the seal now scales with area as the sources suggest. | runs/review/final/physics.txt, kitchen_fixed.jsonl, other_tasks.md; first review: runs/review/scripts/xml_scan.py, front_drawers.py |
| F2 | no | My cost.py run gives fail: the scene is +11.2 % (98 % interval +5.2 to +23.6 %), above the 5 % limit. The Corrector's run gave pass with the scene open at +8.3 % (+2.8 to +14.5 %). The cause is longer episodes, not slower simulation, but the rule counts run time and a fail cannot be waived. | runs/review/final/cost/cost.md, runs/review/final/combine.py; see "The cost result" under checks_run |
| F3 | yes | The cause is missing data in RoboCasa's refrigerator models; the default density is documented engine behaviour, the model files are in no repository, and the Fridge class is the one place all of them pass through. | fix.md level, confirmed in the first review in robosuite/models/tasks/task.py and robocasa/models/fixtures/fridge.py |
| F4 | yes | Key measurement fixed and reproduced bit for bit, seal and mass are as stated on every door, the only changed test is the new one, no warnings, and the texts now report the opposing source and what the strength decides. | runs/review/final/fixed_s2, fixed_s0, pull_s2.csv, pull_s0.csv, physics.txt, suite.txt |
| F5 | yes | Three constants, one method, four lines in Kitchen; no option or flag, and the area law is simpler than the length law it replaces. | fix.diff, evidence/parts.md, my single-part runs of seeds 24 and 48 |

## outcome
reject
returned before: yes

## points
1. Gasket strength: report the opening forces that the mass source S2 measured, correct fix.md and pr_text, and keep the level with a reason or change it. | answered: the forces and the 141 to 158 Pa are in fix.md, pr_text and the code comment; the level stays at the median of S1's 13 appliances, with the reason stated
2. Scaling with door size: scale by area, or justify the length; do not call the force that of the magnetic gasket alone. | answered: one pressure of 65 Pa on the front, measurements redone, texts name suction and gasket together
3. Show what the strength decides on a fixed set of seeds, and put it in pr_text. | answered: 34 of 80 results change at 150 Pa against 19 at 65 Pa; the table rebuilds byte for byte from the run files, and four fresh strong-seal runs agree

## checks_run
```bash
# F=pjl/fixes/open_fridge-F01  V=$F/runs/review/final  U=pjl/fixes/runs/upstream  C=pjl/cases/open_fridge-R01; checks of the first review that the change does not touch were not repeated
$UPSTREAM   # neither repository has moved
git -C $U merge-base pjl/open_fridge-F01 8471065f52d0   # the pinned RoboCasa commit; branch change under robocasa/ = fix.diff = current.diff
$F/runs/fmt/bin/black --check $V/robocasa $V/tests   # the branch's three files: unchanged
diff $F/fix.diff $F/evidence/strong_seal.diff   # only 150 Pa and the 66.7 N limit differ
bash $V/laneB.sh   # the next eight lines
#   $RUN --seed 2 and 0 (logged), --base $C/base.diff --diff $F/fix.diff: hashes 3d267b764280, 4bdf5f674133, as fix.md; the same two with --base $F/current.diff (no earlier approved case)
#   $C/evidence/door_pull.py on both: byte-identical to evidence/pull_fixed.csv and pull_fixed_s0.csv (seed 2 reaches 21.3 N, door stays shut)
#   fresh runs with the fix: single 24, 48, French 29 fail; single 1, 43 succeed; French 6 fails. As is: 1, 24, 48, French 29 succeed. As flips_*.md
#   strong seal: single 1, 14, French 20 fail, 43 succeeds, as seal_strength.md. Mass alone: 24 fails, 48 succeeds; seal alone: 24 fails, 48 succeeds, as parts.md
#   runs/review/scripts/kitchen_pull.py, 6 tasks (OpenToasterOvenDoor and NavigateKitchen new): hinged doors 15.2 kg/m2, open at 23 to 34 N against 7 to 8 N as is (20 N/s ramp, lag included); robot actuators unaffected; 0 warnings
#   $F/scripts/env_lane.sh, env_compare.py on ClearFreezer, StoreDumplings, OpenDishwasher, CloseFridge: nothing outside the fridge changes in the model, 0 warnings
#   $V/physics.py (own): 0 of 131 doors differ from 65 Pa x front, 15.2 kg/m2, half the pull at 2.5 cm, zero at 5 cm, constant below 0
#   $V/suite.sh (suite.py --sample 30 --new <the new test>): 4 tests rerun, none disagrees; only the new test changes
python3 $F/scripts/seal_law.py $F/runs/survey_as_is.jsonl 65 150; python3 $F/scripts/strength_table.py $F/runs/ret $V/strength.md   # both byte-identical to evidence/
# own count from the 80 run.json pairs: 19 success to failure, 12 of them stop at 67 to 89 %
python3 pjl/cost.py --out $V/cost --fix $F/fix.diff --env scene --env french --env OpenDishwasher --env ClearFreezer   # (commands in cost.json) fail: +3.5 % (+1.6 to +10.7 %), 112 runs; slow: scene +11.2 % (+5.2 to +23.6 %); french +10.8 % (+2.8 to +16.0 %); memory equal within 1 MB
python3 $V/combine.py $F/runs/ret/cost $V/cost   # the Corrector's and my pairs of the same fix.diff, 56 each: scene +8.9 % (+4.0 to +13.6 %), french +3.8 % (+1.4 to +8.1 %); per simulated second -0.7 % (-4.1 to +2.3 %) and -0.1 % (-1.6 to +2.5 %)
ffprobe $F/evidence/key.mp4   # 1280x480, 4.02 s, 0.18 MB; written after fix.diff and after runs/fixed, whose hash equals my run's; poster viewed: fixed door shut at 4.2 s; video not rendered again
```
**The cost result.** The verdict is near the line and depends on noise: the same rule gave `pass` with the scene `open` in the Corrector's run
and `fail` in mine, stopped after 14 pairs. While my run's first pair was timed I also read result files, and a sleeping poll ran for part of it; I do not
expect either to matter, but cannot exclude it for that pair. I did not repeat the run to look for another verdict. All 56 pairs together leave
the scene's interval across the limit (from +4.0 %), with a median of +8.9 %, so they do not clear it either.
The extra time is episode length: with the fix the scene's controller waits for the lagging door in seeds 0, 2, 3 and 7 (17 to 33 % longer), and
a simulated second costs the same. Any correction that makes doors as hard to open as real ones may do this in this scene.
**For the human.** F2 is the only reason for the rejection; F1, F3, F4 and F5 are met and all three points are answered. Whether run time that comes only from
longer episodes should count against the limit is a question about the rule, which this review cannot decide.
