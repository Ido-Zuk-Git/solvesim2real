# Fix review slide_rack-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Every Panda, XArm7 and IIWA arm that passed a limit in my cases stopped, and UR5e and Kinova3 were bit-identical throughout (first review); this version gives the same survey results, and the new set-state check holds for 24 further cases in six set-ups; on without a user setting, by a property of the robot model | runs/review/final/my_fix.json, my2_*_fix.json, final_*.json; as-is side in runs/review/my_as_is.json |
| F2 | yes | pass: -4.3 % over my five environments (98 % interval -20.2 to +0.5 %); the negative total comes from stopped arms, whose controller does not run; where no limit is passed it is +0.5 and +0.7 %; memory within 1 MB; the Corrector's run also passes, none open, on the right diff | runs/review/final/cost/cost.md; runs/ret2/cost/cost.json |
| F3 | yes | The torque is applied without a look at the joint limits; the composite controller is the one place all robot classes pass through, and MuJoCo's soft limit is documented behaviour | composite_controller.py run_controller, called in fixed_base_robot.py:148, wheeled_robot.py:123, legged_robot.py:185 |
| F4 | yes | Key measurement fixed and unchanged, tests pass, and a restored state now frees the arm: same motion as without the fix within 0.0001 rad in all my cases; no undisturbed stop was lost, also not with random 150 N pushes on the hand; the PR text gives both flip tests and names the three conflicting pull requests | runs/review/final/key/limit.json, restore_fix.log, final_*.json, suite.log; fix.md pr_text |
| F5 | yes | One method, one property, one line per arm, no user option; the added set-state check is one comparison, runs only while an arm is stopped, and is needed (up to 2.9 rad of unwanted motion without it) | fix.diff; runs/review/restore_fix.txt against runs/review/final/restore_fix.log |

## outcome
approve
returned before: yes

## points
1. Restoring a state after a stop: the arm drove by itself to the old stop pose (Panda 1.51 and 2.54 rad, PandaOmron 1.04 and 2.91 rad, up to 9.35 rad/s), and the PR text said the opposite. Now the stop ends when a state is set: 0.0000, 0.0000, 0.1846 and 0.1868 rad, as without the fix; it is in the test, the scene's states and key measurement are unchanged, the cost was measured again, and the PR sentence is corrected. | answered
2. Pull requests 741, 589 and 584 conflict in `composite_controller.py` and were not named in `## pr_text`. They are named now, with the statement that this fix adds no conflict; I counted 1, 4 and 2 conflict hunks with the fix and with master alone. | answered

## remarks
- The evidence for the iiwa is a laboratory's notes, not a KUKA manual. The PR text says so; a maintainer may ask to leave that arm out.
- No source shows a torque-controlled Franka arm being stopped at this limit in a test. The PR text says this too.
- After a fast crossing the arm overshoots before it returns (up to 0.75 rad on the Omron base in the Corrector's survey). `fix.md` gives the numbers; the PR text only says that braking is limited by the motor torques.
- The -0.1 % run time in the PR text is an average that includes arms that stop early and then cost less. Where no limit is passed the check costs about 0 to 2 %; the PR text gives the 5 us per step next to it.
- A saved simulation state does not record that an arm was stopped: one saved after a stop, with all joints back inside their limits, leaves the arm free. `fix.md` says so, the PR text does not.
- Three RoboCasa tasks I tried (OpenDrawer, PickPlaceCounterToSink, TurnOnMicrowave) do not build here on either version (error in object sampling), so they were not checked. TurnOnStove was.

## checks_run
```bash
# R=pjl/fixes/slide_rack-F01/runs/review/final ; first-review commands and results: runs/review/notes.md
git -C pjl/fixes/runs/upstream merge-base pjl/slide_rack-F01 5ce6643f3092   # the pinned commit; branch diff = fix.diff = current.diff = the patch in fix.md
python3 sim/tools/run.py --upstream   # moved false
bash $R/a.sh   # fix export: my restore.py 0.0000, 0.0000, 0.1846, 0.1868 rad; the Corrector's restore.py gives an identical file; my survey equals the first review except the restored-state case (1.51 rad -> 0); final.py on both versions (TwoArmLift, JOINT_POSITION, Door IIWA at 50 Hz, Stack XArm7, PickPlaceCan PandaOmron, hard_reset=False; 4 seeds each): freed after a set state in all, 0 stops lost in 16 plain and 23 pushed stopped runs
bash $R/b.sh   # seed 7: as is e031a47b success, fix and current.diff bf702326 failure, rack 204 mm out, limit.json identical to evidence/limit_fix.json; suite sample: 35 tests, 0 disagree; fresh flips, 6 seeds: 4 change for demo and fix alike, all success to failure; merged code: 860 9 passed, 878 6 passed
pytest test_joint_limit_stop.py test_action_playback.py in $R/m868   # 10 passed
black --check, isort --check (pjl/fixes/runs/style-env, in a full tree of the branch)   # clean
GitHub list of open pull requests   # 94, none that the Corrector had not seen; conflict hunks of 741, 589, 584 in composite_controller.py: 1, 4, 2 with the fix and with master
python3 pjl/cost.py --out $R/cost ... (scene, Lift Panda stops, Door Panda inside, Stack XArm7 inside, Door IIWA; alone)   # pass, -4.3 %
frames of evidence/key.mp4 ($R/sheet.png)   # the fixed run has hash bf702326 and the sha256 of fix.diff; the arm stops, the rack stays out
```
