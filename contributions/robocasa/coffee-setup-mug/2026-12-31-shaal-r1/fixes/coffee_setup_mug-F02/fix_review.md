# Fix review coffee_setup_mug-F02

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | One model file serves every user of this hand, and the fix now has evidence on 26 RoboCasa categories. On my 16 new cutlery draws with realistic masses it holds 16, as is 14, and the squeeze rises on every one. | runs/review/final/hold/; evidence/hold_objects.md (24 sampled runs bit-identical); first review: 4 robots, 3 control rates |
| F2 | yes | Run time -0.2 % (98 % interval -2.6 to +4.6 %, limit 5 %) on the scene and three environments; the patch has not changed since; peak memory differs only by noise. | runs/review/cost/cost.md, runs/review/mem/; evidence/cost.md |
| F3 | yes | The cause is two numbers in the hand's own model file; the engine's actuator works as documented, and no global default changes. | panda_gripper.xml:10-11; `## level` confirmed; only PandaGripperBase loads the file |
| F4 | yes | Key measurement, tests, flips and merges reproduce, and the two side effects (deep contacts on very light objects, sideways creep) are now measured and stated in the PR text. One range in the PR text is too narrow: first remark. | runs/review/final/; `## correctness`, `## pr_text`; points 1 to 3 |
| F5 | yes | Three numbers per finger, each with a measured need. kp 30000 gives thin cutlery more force but holds nothing more, and presses the pads together through one light fork. | evidence/hand.md; runs/review/final/hold_kp/ |

## outcome
approve
returned before: yes

## points
1. RoboCasa objects other than the mug, with F01's real densities, the dependence of the two fixes, and robocasa pull request 257 in the PR text. All are there. The Corrector's table rebuilds exactly from the raw runs, and the 24 runs I repeated are bit-identical. My 16 new draws of fork, knife, spoon and spatula agree: deepest contact at most 4.9 mm at the library's masses and 1.0 mm with F01's densities; with those, no pads touch and nothing held is lost. | answered
2. The statements about thin objects. The 6 mm are now the distance of the fingers, equal to the width for rigid boxes only, and the sentence that nothing thinner is grasped is gone. The force given for thin cutlery is that of the Corrector's draws; mine go lower (first remark). | answered
3. The creep over 10 s. Six widths are given, it is called a larger unreal motion up to 40 mm, and the PR text asks to merge pull request 892 together with this fix. All three creep files are bit-identical in my repeat. With both, my 120 fresh runs give the same result on every seed: 16 of 30 (3 success to failure, 13 failure to success) and 33 of 90 (4 and 29). | answered

## remarks
- Before sending, widen one range in the PR text. It says "21 to 25 N on some forks and spoons with realistic masses". In my new draws the thinnest cutlery gets less: 6 of 16 draws (5 models) are below 21 N, the lowest 6.8 N on fork_5, then spoon_21 11.1, spatula_4 13.3, knife_22 17.7 and fork_3 17.8 N. As is, the same objects get 0.9 to 2.3 N, and all stay held with the fix. Suggested: "7 to 25 N on some forks, knives, spoons and spatulas with realistic masses". `fix.md` has the same narrow range in `## generality`, `## interactions` and `## balance`.
- This fix is best merged with two open pull requests: robosuite 892 (without it a held object creeps sideways under a steady load) and robocasa 257 (without it the pads sink up to 7.8 mm into cutlery of a few grams, and one 1.8 g fork is lost). The PR text asks for both. The flip results do not need 892.
- Pull request 893 changes the same lines and keeps 20 N. The one merged second needs damping 620 and the 30 N limit, as the PR text says.
- No source says in words whether 30 N is per finger or the sum of both. `fix.md` and the PR text say so.
- The upper end of my cost interval, +4.6 %, is close to the limit because I used few runs on a machine with other load. The fix adds no computation, and the Corrector's larger test gives -0.6 % (-1.5 to +0.2 %).

## checks_run
```bash
# first review
git -C pjl/fixes/runs/upstream merge-base pjl/coffee_setup_mug-F02 5ce6643f3092639d08f7b0f90ed1c6a84f50552c   # the pinned commit; upstream has not moved (sim/tools/run.py --upstream)
git -C pjl/fixes/runs/upstream diff 5ce6643f3092639d08f7b0f90ed1c6a84f50552c pjl/coffee_setup_mug-F02   # equal to fix.diff; current.diff = base.diff + fix.diff
gh pr list --repo ARISE-Initiative/robosuite --state open --limit 200 --json number,title,files   # 855, 878, 888, 892, 893 change the gripper file: all in fix.md
bash pjl/fixes/coffee_setup_mug-F02/runs/review/merges.sh   # 878 and 893 conflict, 855, 888 and 892 merge cleanly, as stated
pytest tests/test_grippers   # in the Corrector's merged trees: 892 14 passed, 893 with damping 620 11 passed, with 410 its timing test fails, 855/878/888 10 passed each
pytest test_panda_gripper.py   # the new test on the code as is: 3 fail with 5.2, 10.2 and 20 N
bash pjl/fixes/coffee_setup_mug-F02/runs/review/batch1.sh   # suite: 260 -> 263 passed, same 1 failure, sample of 34 agrees; key: 5.8 N, 57.9 deg, failure -> 28.5 N, 4.0 deg, success, same hash with fix.diff and current.diff; flips: see remarks
bash sim/tools/pyrun.sh pjl/cases/coffee_setup_mug-R01/evidence/measure_mug.py pjl/fixes/coffee_setup_mug-F02/runs/review/key_R01.json both=pjl/fixes/coffee_setup_mug-F02/runs/review/r01   # F01 still shows: 338.6 g, 0.181 N m, 6.0 deg, success
uvx black@22.10.0 --check; uvx isort@5.13.2 --check   # the changed test file, in the repository: clean
evidence/hand.py on runs/trees/asis and runs/trees/fix   # bit-identical to the Corrector's results
runs/review/creep.py on runs/trees/asis, fix, m892   # 3.5 N for 10 s: 20 mm box 1.8 / 7.3 / 0.03 mm, 40 mm box 3.6 / 17.3 / 0.03 mm
bash pjl/fixes/coffee_setup_mug-F02/runs/review/hold.sh   # 47 pairs: 16 RoboCasa categories, this hand on 4 robots, 3 control rates; 30 N on the cube; Rethink and Robotiq 2F-85 hands bit-identical (5 of 5)
bash pjl/fixes/coffee_setup_mug-F02/runs/review/holdmass.sh   # cutlery at 1, 10 and 30 times the library mass: point 1
bash pjl/fixes/coffee_setup_mug-F02/runs/review/cost.sh   # pass: -0.2 %, interval -2.6 to +4.6 %
evidence/grasp_env.py NutAssemblySquare Panda, seeds 1 and 2, 6 runs per side   # peak memory median 849 -> 827 and 841 -> 822 MB: noise
runs/fixed/run.json, evidence/key.mp4   # the video's run used fix.diff (sha256 55808f01...); frames looked at
explanation.html against runs/explanation_before.html, word by word   # only the minor corrections of ruling.md
# final ruling (runs in pjl/fixes/coffee_setup_mug-F02/runs/review/final/)
shasum -a 256 pjl/fixes/coffee_setup_mug-F02/fix.diff; git -C pjl/fixes/runs/upstream diff 5ce6643f3092639d08f7b0f90ed1c6a84f50552c pjl/coffee_setup_mug-F02   # 55808f01..., unchanged and equal to the branch: suite, style, key measurement, R01, flips, cost and video of the first review stand
python3 sim/tools/run.py --upstream   # robosuite and robocasa have not moved
gh pr list --repo ARISE-Initiative/robosuite --state open; git merge-tree with 855, 878, 888, 892, 893   # the same five; 878 and 893 conflict, the others merge cleanly
gh pr view 257 --repo robocasa/robocasa   # open, head 1814ec5; runs/trees/robocasa_f01 equals that commit file by file
evidence/hold_table.py runs/ret/hold   # the same file as evidence/hold_objects.md; cutlery medians confirmed with claims.py
bash pjl/fixes/coffee_setup_mug-F02/runs/review/final/final.sh   # creep: 3 of 3 files bit-identical; hold: 24 of 24 repeats bit-identical; 64 runs on 16 new cutlery draws: held 16 -> 16 (library), 14 -> 16 (F01)
# in the same script: 4 further categories with F01's densities (cinnamon, reamer, strainer, plate): what was held stays held, plates are not gripped by this test on either side; can_opener, bottle_opener, asparagus and lollipop did not run (the kitchen found no model for them)
python3 pjl/fixes/coffee_setup_mug-F02/runs/review/final/flipcheck.py   # fix + 892, 120 fresh runs: 30 of 30 and 90 of 90 seeds agree
bash pjl/fixes/coffee_setup_mug-F02/runs/review/final/after.sh   # 4 logged runs again: the same rows as creep_scene.md; kp 30000 on the 16 new draws: 13 to 31 N, 16 held, pads touch through fork_5
```
