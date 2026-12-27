# Fix review plate_push_swap-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | All four hands with one motor, two jaws and no tie are covered. Hands with separate finger motors, or already tied, are untouched. The Robotiq part belongs here: the bug is in the current version, and PR 435, which has the same tie, has been open since 2023. | runs/review/own_with.json against own_without.json: one-finger pushes in 6 robot, hand and environment combinations, 5 of them not run by the Corrector, other jaw follows in all (Panda in Stack 39.80 / -0.22 -> 11.45 / 11.42 mm); XArm7, Jaco and Robotiq 3-finger runs bit-identical |
| F2 | yes | Pass in both cost runs, nothing left open; one constraint row per hand; no consistent change in memory. | runs/review/cost/cost.md: -0.7 % (98 % interval -5.3 to +0.7 %, limit 5 %) over 5 environments, 4 of them not in the Corrector's cost run; fix.md: +0.2 % (-3.9 to +2.9 %) |
| F3 | yes | The missing part is a piece of the hand's mechanism, so the hand's model file is the right level. MuJoCo offers the joint equality for this, and robosuite's xarm7_gripper.xml already uses one. | fix.md, section level, confirmed in the model files and in legged_manipulator_model.py (its equality removal only touches named body parts) |
| F4 | yes | Key measurement fixed; signs agree with the URDF mimic joints and the joint axes; free closing and grasp force unchanged; the only suite differences are the 4 new tests. 14 per-environment tests were not run for lack of memory, on either version. | runs/review/key_ev/fingers.json: gap 31.28 -> 0.09 mm, failure -> success; runs/review/bench; runs/review/suite.jsonl and fresh.jsonl; evidence/key.mp4 is made from the run with state hash 185e258feca1dee8, which I reproduced |
| F5 | yes | One XML element per hand and one test; no option, flag or Python change. The stiffness values are Menagerie's, and MuJoCo's defaults measurably fail on the 2F-85. | fix.diff; evidence/bench.md (defaults: 62.7 / 7.0 mrad, fix: 35.0 / 31.5), read, not re-run |

## outcome
approve
returned before: no

For the human, none of it a condition:
- PR 435 is named in the PR text and in `## upstream_status`, and both describe it correctly. If it is merged first, the two Robotiq cases of the new test must go together with the two Robotiq model changes: that pull request moves the actuator to a tendon, and the test finds the finger joints through the actuators.
- The 2F-85 fails the scripted Lift grasp with and without this fix. It has another defect, which the tie reduces but does not remove (fix.md says so; the PR text does not).
- In the scene the fix gains 11 seeds and loses 2 (35, 45). With pull request 878 and a higher arm gain the case found no effect on success; the finger gap remains.
- The commit's author is a placeholder and must be set before sending.

## checks_run
```bash
# F=pjl/fixes/plate_push_swap-F01; O=$F/runs/review; U=pjl/fixes/runs/upstream; B=5ce6643f3092639d08f7b0f90ed1c6a84f50552c; PY as in SCENE.md (not included)
python3 sim/tools/run.py --upstream                                   # moved: false
git -C $U merge-base $B pjl/plate_push_swap-F01                       # the pinned commit
git -C $U diff $B pjl/plate_push_swap-F01                             # byte-identical to fix.diff and current.diff
bash $F/scripts/key.sh $F $O/s25 $O/key_ev                            # gap 31.28 -> 0.09 mm; same hash with fix.diff and with current.diff; no earlier fix to check
bash $F/scripts/bench.sh $PWD/sim/robosuite $PWD/$U $O/bench          # equals evidence/bench.md (absolute paths needed)
$PY $O/own_env.py sim/robosuite $O/own_without.json                   # my own script: the other jaw stays
$PY $O/own_env.py $U $O/own_with.json                                 # the other jaw follows; 3 other hands bit-identical
bash $O/suite_parts_sample.sh $U pjl/plate_push_swap-F01 $B $O/suite.jsonl   # suite.py --sample 30 per part: 308 tests rerun, 306 agree; 2 absent because the process was killed for memory
python3 pjl/suite.py ... -k 'BASIC and (Arms or Lower)' --fresh       # that part, repeated: at the memory limit, the pinned version was killed too
python3 pjl/suite.py ... -k '<one test>' --fresh                      # its 6 tests, one per process: same outcomes on both versions (fresh.jsonl)
$PY $F/scripts/env_test.py $U all_environments ToolHang               # exit 0
$PY $F/scripts/env_test.py $U env_determinism PickPlaceCan            # exit 0; the other per-environment results read from the Corrector's logs, not re-run
$PY -m pytest $O/newtest/test_coupled_fingers.py                      # on the pinned version: 4 of 4 fail
$F/runs/style/bin/black --check; isort --check-only                   # on tests/test_grippers: clean
$RUN --no-log --seed 4|35|45, as is, with fix.diff, with demo.diff    # 4 gained, 35 and 45 lost; fix and demo give the same hash; the other seeds not re-run
$PY $F/scripts/envrun.py ... --mode lift --seed 5                     # Panda, Sawyer, IIWA lift on both versions, Panda holds with 20 N per finger; UR5e fails on both
python3 pjl/cost.py --out $O/cost ...                                 # pass, -0.7 %, nothing open
curl PR 435, its diff, the three URDF xacros, Menagerie hand.xml and 2f85.xml   # PR 435 open, has the tie in both Robotiq files; the five sources equal runs/sources
```
