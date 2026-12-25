# Fix review two_arm_lift-F02

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | The exclusion travels with the Sawyer model into every environment. In all registered environments, objects and door hinge included, only this pair touches as is and none with the fix. The closest other case, the UR5e, never touches at any physics step; robots not using the model stay bit-identical | `runs/review/survey_objects_as_is.md`, `survey_objects_fixed.md`, `substeps.txt`, `rollouts.txt`, `gr1_fixed.txt` (`GR1FixedLowerBody`, which the Corrector could not build: no such contact) |
| F2 | yes | `cost.py` passes: +1.1 % (98 % interval -0.4 to +4.7 %). Wipe with the Sawyer stays open: median +5.3 % over 80 pooled pairs, interval 4.7 to 5.5 %, so not clearly above the limit. That time is Wipe's own reward code, skipped as is because of the false contact; `mj_step` itself is 4-6 % faster | `runs/review/cost/cost.md`, `pool_wipe.txt`, `wipe_profile.txt`, `wipe_same_state.txt` |
| F3 | yes | MuJoCo documents the exception for a parent fixed to the world, so it is not an engine bug. The missing information is the maker's exclusion of this pair, and it belongs in the robot's model file | MuJoCo 3.9.0 `doc/computation/index.rst` lines 1648-1652 and `engine_collision_driver.c` line 308; Rethink SRDF line 92 ("Adjacent"); MuJoCo Menagerie `sawyer.xml` line 211 |
| F4 | yes | Gap is 0.08 + 0.23 - 0.07 - 0.24 = 0 m at every joint angle, so no true contact is lost, and other self-contacts still occur. Seed 2 lifts the pot 196.3 mm instead of 0; seeds 0-19: 10 failures become successes, none lost. Only the 8 new tests change, and `[Sawyer]` fails without the fix. The video is as is against `fix.diff` | `runs/review/fixed/run.json`, `current/run.json`, `flips/flips.md`, `torque/table.md`, `suite.json`, `test_without_fix.txt`, `substeps.txt`; `## video` of `fix.md` |
| F5 | yes | One `<exclude>` line, a comment and one test; no knob, flag or gate. A generated rule in the core would give the same result today with more code | `fix.diff`; `## level` and `## balance` of `fix.md` |

## outcome
approve
returned before: no

## checks_run
```bash
# scripts and outputs are in pjl/fixes/two_arm_lift-F02/runs/review/ ; PY, RUN as in SCENE.md (not included)
git -C pjl/fixes/runs/upstream merge-base 5ce6643f3092639d08f7b0f90ed1c6a84f50552c pjl/two_arm_lift-F02   # the pinned commit; upstream master fetched: still the same commit
git -C pjl/fixes/runs/upstream diff 5ce6643f3092639d08f7b0f90ed1c6a84f50552c pjl/two_arm_lift-F02   # identical to fix.diff; current.diff equals fix.diff (no earlier fixes)
bash pjl/fixes/two_arm_lift-F02/runs/review/scripts/all.sh   # the next seven lines
#   $RUN --variant sawyer --seed 2, as is / --diff fix.diff / --base current.diff: pot 0 / 196.3 / 196.3 mm; the last two have the same state hash
#   survey_objects.py on both exports: as is only base_col / link0_collision touches, with the fix nothing
#   torque_all.sh: table identical to the Corrector's (0.0004 rad/s as is in five environments, 2.1-2.25 rad/s peak with the fix)
#   flip.py, sawyer seeds 0-19: "10 of 20 results change (0 success to failure, 10 failure to success); a harmless change flips 2 of 40: flips"
#   panda and panda_parallel, seeds 11-13, with the fix: 6 of 6 equal the baseline
#   wipe_done.py: Sawyer ends after 1 step as is, 200 of 200 with the fix; rollout.py seed 4: Stack IIWA, Door Kinova3, TwoArmPegInHole parallel UR5e, NutAssembly Jaco bit-identical
#   suite.py --sample 30 --new tests/test_robots/test_all_robots.py: 39 tests rerun, 0 disagree; only the 8 new tests changed
python3 -m black --check / python3 -m isort --check   # in a clone of the branch, on tests/test_robots/test_all_robots.py: both pass
$PY -m pytest -q tests/test_robots/test_all_robots.py   # in that clone with the pinned sawyer/robot.xml: [Sawyer] fails, 8 pass
$PY runs/review/scripts/ur5e_substeps.py   # both exports, contacts at every physics step: UR5e base / shoulder never; Sawyer pair in every step as is, never with the fix; a real link1 / link5 contact still occurs
bash runs/review/scripts/cost.sh   # "pass: run time +1.1 % (98 % interval -0.4 to +4.7 %, limit 5 %) over 4 environments, 122 runs; open: Wipe_Sawyer"
python3 runs/review/scripts/pool_wipe.py   # Wipe, the Corrector's 40 pairs and these 40: median +5.27 %, interval 4.74 to 5.52 %, undecided
$PY evidence/wipe_record.py   # reward() 5 ms as is, 53-88 ms with the fix, per 200-step episode (profiled); rest of step() -1.7 to +0.7 %
$PY evidence/wipe_same_state.py   # mj_step on the same states: -4.4 % and -5.9 % with the fix
$PY runs/review/scripts/gr1_fixed.py   # GR1FixedLowerBody with the BASIC controller, 201 poses: no such contact
curl <Rethink SRDF, MuJoCo doc and source, Menagerie sawyer.xml>   # the lines cited under F3 read and confirmed
ffmpeg -ss 6 -i evidence/key.mp4 -frames:v 1 runs/review/key6.png   # labels "as is" / "fixed"; at t = 7 s the pot is lifted only on the right
```
