# Fix review coffee_setup_mug-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Every category that needs it gets a value, by itself, in all three registries; the default 100 stays. All 3134 models build on the final branch, and my 12 other tasks behave exactly as on the version that I reviewed first. | `runs/review/final/survey_cmp.json`, `runs/review/part_gen.log`, `runs/review/xmlpath.py` |
| F2 | yes | pass: run time -0.3 % (98 % interval -1.7 to +1.7 %, limit 5 %) over the scene and three tasks (24 runs); the Corrector's run on the final branch also passes, with nothing left open. | `runs/review/cost2.sh`, `runs/review/cost_final/cost.md`; `runs/cost/cost.json` |
| F3 | yes | The cause is robocasa's object table and `MJCFObject`, which writes the number on the geoms. Both are corrected there; MuJoCo and robosuite only use the number they are given. | `## level`; robocasa `kitchen_object_utils.py`, `objects.py` (`_get_geoms`) |
| F4 | yes | The fault of the first review is gone: objects keep mass, centre of mass and inertia through a save and restore with `env.sim.model.get_xml()`. The live model did not change, and the key measurement is as stated (22.6 to 338.5 g, turn in the hand 5.4 to 72.0 deg). | `runs/review/final_restore.py`, `runs/review/step2.log`, `runs/review/part_key.log`, `runs/review/part_equal.log` |
| F5 | yes | One existing parameter gets one number per category, plus one condition of one line. The value 1e-6 is needed: with 0, `WarmCroissant` seed 0 does not load after a save (my run). | `## balance`; `runs/review/final_restore.py` on `runs/review/tree_visual0` |

## outcome
approve
returned before: yes

## points
1. Objects must keep their mass when a model is saved and restored through `env.sim.model.get_xml()`. Done in commit 1814ec5: the category's density goes on collision geoms only, 1e-6 on the others. My check: 18 objects in 8 tasks (one with another robot), after one and after two cycles, have restored / live mass 1.000000 and the same centre of mass and inertia tensor; before, the factors were 3.5 to 14.7 in the task that I compared. Over all 3134 models the ratio is 0.999995 to 1.000003. The live mass, inertia and density of all 3134 are bit-equal to the version before the return. | answered
2. Correct the two statements that were "read in the code, not run". Both now say what was measured, and name which save path keeps the masses, for old and for new recordings. My check: 6 published recordings give mugs of 14.8 to 22.6 g on the branch, as the text says; `## stand_in` names the restore as a difference between stand-in and branch. | answered

## remarks
- Results of existing policies and leaderboards will change, mostly downwards with the default grip. The PR text says so.
- 69 of the 191 values are estimates, as the PR text says. I checked a sample of the sourced ones in the first review (USDA potato, apple, cabbage, pita; four IKEA weights; the arXiv section): all are as cited.
- One value per category leaves a spread: 57 of the 1533 models of the two default registries weigh more than twice their category's median, and 88 less than half. This is small against the present error of about 10 times.
- After a restore through `env.sim.model.get_xml()`, bodies that are not objects (fixtures, robot) still change mass, before and after this fix alike. The PR text says so. It needs its own change, in the save path.
- `TomatoSlice004` is 6 m wide in the asset pack, so its mass goes from 2.7 t to 27 t. It was unusable before too; an entry in the table's `exclude` lists would be a small separate change.
- The upstream test suite says almost nothing here (1 test passes, 11 fail or do not import, before and after).
- Small slip in `fix.md`, not in the PR text: `## generality` refers to "`## cost`, seed 5", which `## cost` no longer describes.

## checks_run
```bash
# $F = pjl/fixes/coffee_setup_mug-F01, $R = $F/runs/review, $C = pjl/cases/coffee_setup_mug-R01; run under bash
# --- final ruling, on commit 1814ec5
git -C pjl/fixes/runs/robocasa merge-base pjl/coffee_setup_mug-F01 8471065f52d0   # the pinned commit; $UPSTREAM and ls-remote: still the upstream head
git -C pjl/fixes/runs/robocasa diff 8471065f52d0 pjl/coffee_setup_mug-F01 | cmp - $F/send.diff   # equal; also equal to the diff in fix.md; fix.diff = current.diff
gh pr list -R robocasa/robocasa --state open --limit 100 --json number,title,files   # 23 open, only 255 changes one of the three files
git -C pjl/fixes/runs/robocasa merge-tree --write-tree --name-only pjl/coffee_setup_mug-F01 FETCH_HEAD   # PR 255: merges cleanly
uvx --with 'click<8.1' black==22.10.0 --check $R/final/*.py   # the three changed files are clean
bash $F/evidence/py.sh $F/runs/tree_after $R/groups.py   # 17994 of 76791 geoms have their group only from a default class; the live masses below show that the new line still sees it
bash $F/evidence/py.sh <tree> $R/final_restore.py <task> <seed> <robot>   # final branch, 8 tasks: factor 1.000000, once and twice; pinned and returned version, PickPlaceStoveToCounter: 3.5 to 14.7; density 0, WarmCroissant: "body mass is too small"
bash $R/step2.sh   # log: $R/step2.log. Stopped after its survey of the final branch (3134 models, 0 failed); the rest ran as the three parts below
python3 $F/evidence/survey_cmp.py $R/final/survey_cmp.json $F/runs/survey_after_returned.json $R/final/survey_after.json $F/runs/restore/survey_before.json   # my survey against the Corrector's kept ones: live equal 3134 of 3134, restored / live 0.999995 to 1.000003
bash $R/part_key.sh   # seed 21: 22.6 -> 338.5 g, turn 5.4 -> 72.0 deg, success -> failure; fix.diff, current.diff and branch have one state hash, the same as the run in key.mp4; model differs only in paths and mesh_polynormal
bash $R/part_equal.sh   # stand-in = branch on 8 of 8 seeds not used before (28 33 44 50 59 p15 p22 p29); suite.py --sample 30: no test changed (1 passed, 4 failed, 7 errors on both)
bash $R/part_gen.sh   # my 12 tasks of the first review: 12 of 12 the same as on the returned version, no warnings, finite
bash $F/evidence/py.sh $F/runs/tree_after $F/evidence/restore_published.py $R/final/published_after.json 6   # 6 mugs, 14.8 to 22.6 g; 607 of 607 recordings keep inertiagrouprange
bash $R/cost2.sh   # pass: run time -0.3 % (98 % interval -1.7 to +1.7 %, limit 5 %) over the scene and three tasks (24 runs); nothing else running
# flip tests: not run again, fix.diff is unchanged since the first review (below); the counts in the PR text match case.md, ruling.md and evidence/flips_*.md
# --- first review, on commit ee5bcc4
bash $R/step1.sh   # key measurement; stand-in = branch on 10 more seeds; 12 tasks against pinned robocasa: masses scale, no warnings, contact at most 0.31 mm deeper
#   flip.py --fresh, Judge's seeds: 18 of 30 (17, 1), harmless 3 of 60; case's seeds: 8 of 20 (8, 0), harmless 1 of 40; Judge's seeds at 30 N: 13 of 30 (11, 2), harmless 4 of 60. All as in fix.md
#   flips of the case at 30 N and 70 N, and of the Judge at 70 N: not run again; counts recomputed from evidence/flips_*.md
#   GR1FixedLowerBody: not run, its controller is not installed
bash $F/evidence/py.sh <tree> $R/restore2.py <task> <seed>   # the fault behind the return: env.sim.model.get_xml() did not keep the masses
bash $F/evidence/py.sh <tree> $R/ladle_damp.py <scale>   # the falling ladle is explained by the fixed joint damping
bash $F/evidence/py.sh $F/runs/tree_after $R/xmlpath.py   # an .xml path gets its category's density; exactly 7 of 198 categories keep 100
ffmpeg ... $F/evidence/key.mp4   # looked at frames: same seed, camera and window as the case; the fixed mug swings down in the hand and falls over
```
