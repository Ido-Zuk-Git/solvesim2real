# Fix review turn_on_sink_faucet-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | The stored values (2, 1, 0.5) sit on both lever joints of all 50 sinks and on no other joint; one class loads them all, automatically, and only those joints change. Confirmed in 14 kitchens, in a task the Corrector did not run (WashLettuce, 3 kitchens) and with GR1FloatingBody and PandaMobile | runs/review/survey.py, models_cmp.py, wash.py; q2.txt |
| F2 | yes | Own run: pass, -0.3 % (98 % interval -4.3 to +3.6 %, limit 5 %) over 5 environments, nothing open; WashLettuce, my choice, +0.9 % over 10 pairs; no clear memory difference | runs/review/cost/cost.md; the Corrector's cost.json is for the right diff |
| F3 | yes | The cause is stored model data that git ignores (.gitignore, fixtures/**/model.xml), so the loader class is the deepest level a pull request can reach; armature and friction loss work as MuJoCo documents, and robosuite holds no faucet values | fix.md ## level, checked in sink.py, .gitignore and the asset files |
| F4 | yes | Seed 12 goes from 0.370 rad (failure) to 0.419 rad (success); 0.2 N m does not open the lever, 0.4 N m opens and closes it, and it stays put untouched; no solver warnings. The damping is an estimate, declared as such, and hardly affects results. One new failure (seed 0) is reproduced and declared | runs/review/lever.json, sinks_fixed.json, wash_branch.json, branch/; evidence/damping.json |
| F5 | yes | One table of four values and one loop, no option or flag; the firm friction setting has a measured need (up to 0.18 rad of sagging without it) and the other three replace wrong values | the branch diff; evidence/sinks_soft_friction.json (read, not re-run) |

## outcome
approve
returned before: no

## checks_run
The judged fix is the RoboCasa commit 3a041b8 (`evidence/robocasa_fix.patch`), not `fix.diff`. The stand-in is equivalent to it for every newly built kitchen tested: all compared fields of the compiled model are identical in 14 kitchens (mesh, texture and bounding-volume fields were not compared), and 10 of 10 episodes have the same state hash. It differs only for models restored from a saved XML, where the real fix leaves the stored values alone.

Not re-run: 46 of the 84 branch episodes, the damping, armature and soft-friction variants, and the RoboCasa determinism test (its result files were read: 0 of 372 pass on both sides as shipped, 30 of 30 without the mocks).

For the human, not blocking: (1) the fix card prints `fix.diff`, the stand-in; the patch to send is `evidence/robocasa_fix.patch`. (2) `fix.md` cites a secondary source saying EN 817 allows up to 3 N m after the endurance test; the PR text does not mention it, and a maintainer may raise it. (3) The PR text says playback was "read in the code, not run"; it has now been run and holds. (4) The commit author is a placeholder.
```bash
F=pjl/fixes/turn_on_sink_faucet-F01; R=$F/runs/review; C=pjl/cases/turn_on_sink_faucet-R01
python3 sim/tools/run.py --upstream   # neither robosuite nor RoboCasa has moved
git -C pjl/fixes/runs/robocasa show pjl/turn_on_sink_faucet-F01   # one commit on the pinned 8471065; diff = evidence/robocasa_fix.patch
git -C pjl/fixes/runs/upstream diff 5ce6643f standin/turn_on_sink_faucet-F01-DO-NOT-SEND   # = fix.diff = current.diff; base.diff is empty
python3 -I $R/survey.py sim/robocasa/robocasa/models/assets   # 100 joints with (2, 1, 0.5), all in fixtures/sinks; no handle joint elsewhere
ffmpeg -i $F/evidence/key.mp4 ...   # frames looked at: seed 12, as is does not open, fixed opens and is held at 13.100 s, the end time of the branch run
bash $R/q1.sh   # seed 12: as is c496a758, 0.370 rad, failure; --diff fix.diff, --base current.diff and the real branch all 6f6a1721, 0.419 rad, success
                # 37 episodes on the branch: all hashes equal the Corrector's; 1 success to failure, 9 failure to success (seed 12, run apart, is a tenth)
                # 9 episodes with the stand-in: all hashes equal the branch; sinks.py on both sides: identical to evidence for all 50 sinks
                # (its model comparison failed on a mistake in my script; repeated in q2.sh)
"$PY" $C/evidence/lever.py $R/lever.json --csv $R/lever.csv $R/s12_asis $R/s12_branch   # same numbers as evidence/lever.csv; at most 0.48 N m from the hand
black --check pjl/fixes/runs/robocasa/robocasa/models/fixtures/sink.py   # 22.10.0: unchanged
bash $R/q2.sh   # models.py in 14 kitchens; wash.py: as is 0.9 N m does not open the lever, fixed 0.4 N m opens it in 0.25 s; 0 warnings; SpotWithArmFloating could not be built (missing camera)
"$PY" $R/models_cmp.py $R/m_branch.npz $R/m_standin.npz   # IDENTICAL in 14 of 14 kitchens
"$PY" $R/models_cmp.py $R/m_asis.npz $R/m_branch.npz   # only the two lever joints and quantities derived from them differ
bash $R/q3.sh   # playback: restored as-is model keeps 2 / 1 / 0.5 on the branch, not with the stand-in
                # suite.py --sample 30 (no --new: the fix adds no test): 0 disagreements, 260 passed, 61 skipped, 1 failed on both sides, 0 changed
                # cost.py: pass, -0.3 % (-4.3 to +3.6 %), 5 environments, 44 runs
```
