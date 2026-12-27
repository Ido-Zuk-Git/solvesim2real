# Fix review pick_place_can-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | The values belong to the Franka Hand model, so every use of it gets them without a setting: 9 set-ups of my own (among them Kinova3 and XArm7 with this hand, TwoArmTransport, PickPlaceMilk at 100 Hz, 10 and 50 Hz, 1 ms physics step, whole-body IK) start closing 0.21 s after the command at 92-93 mm/s; 4 of my own without the hand and the Corrector's 14 are bit-identical. | runs/review/final/gen.txt, survey.txt; fix.md generality |
| F2 | yes | My run passes: +0.8 % (98 % interval -9.7 to +2.4 %, limit 5 %) over 5 environments, none open; the Corrector's, on this same fix.diff, +0.2 % over 11. Median memory differs by -12 to +23 MB. | runs/review/final/cost/cost.md; runs/cost2/cost.json |
| F3 | yes | The cause is robosuite's own hand model and a gripper controller without a delay. MuJoCo's actuator delay needs 3.5 while setup.py allows 3.3.0, and I reproduced that it closes the hand after a reset (41.7 to 23.4 mm although told to open). Delay in the controller core, value in the gripper model, no global default changed. | sim/robosuite/setup.py:21; runs/review/final/reset_open.txt; fix.md level |
| F4 | yes | Key measurement reproduced exactly: closing starts at 0.202 s (0.048-0.063 as is) at 92 mm/s, opening from the can at 0.303-0.306 s, seed 28 no longer lifts the can. No upstream test changes, the new test fails without the fix, no warnings, energies as before; key.mp4 shows this version. | runs/review/final/sim_delay.txt, hold.txt, measure.txt, side.txt, serial/, sheet.png |
| F5 | yes | One property, one queue and three drive values, no flag; smaller than the first version. Without the gain opening slows to 33 mm/s, without the speed change it starts at 0.52 s, without the delay closing starts at once (seed 24, re-run). | runs/review/final/ablation.txt; fix.md balance |

## outcome
approve
returned before: yes

Remarks, not conditions:
- With a recorded model XML the closing speed varies more than in the 10 demonstrations of the PR text: 155-261 mm/s in my 7 (demo 100: 155, demo 52: 197). The PR text states its range for its own 10, which is right.
- Without the coupling the fingers can still drift apart: 2.7 mm half difference on PandaOmron with whole-body IK, 1.6 mm as is, in free air. Pull request #892 is what addresses this.
- `fix.md`, upstream_status, still calls the coupling fix "not yet a PR"; the PR text names #892, which is right.
- Not re-run: most of the 320 upstream tests, the timing with #878 and #888 merged, and the real-hand data (unchanged since the ruling). `test_all_environments` and `test_environment_determinism` were run for TwoArmLift, NutAssembly, Door and Stack here, and for four others on the first version. TwoArmTransport with two Sawyers stays not run.

## points
1. Remove the finger coupling (P3) from the fix, the test, the docs, `fix.md` and the PR text, keep delay, closing speed and `speed`, and say that the other fix carries P3. | answered (the diff against the first version is only the equality, the mirror check and its docstring)
2. Redo every measurement the change affects on the new `fix.diff`, and say which old numbers stay. | answered (key measurement, side effects, survey, grip force, handover, reset and flips re-run by me: all equal)
3. Show that the patch works with and without `plate_push_swap-F01`, in either order. | answered (my own merge gives the same tree in both orders; #892 has the same change as the copy; its 25 N test fails with both applied and passes with 60 N, as the PR text says)
4. PR text: playback with a recorded XML, the coupling as a separate pull request, speeds as measured. | answered (playback re-run on 7 demonstrations; #892 is the right number)
5. Commit author as asked, no `Co-Authored-By` trailer, no "Generated with" line. | answered (commit 87a12e9f and the PR text checked)

## checks_run
```bash
# C=pjl/cases/pick_place_can-R01, F=pjl/fixes/pick_place_can-F01, R=$F/runs/review/final, U=pjl/fixes/runs/upstream, P=5ce6643f3092639d08f7b0f90ed1c6a84f50552c; $RUN, $PY as in SCENE.md (not included)
# A, B = exports without and with the fix, sim/.exports/robosuite-5ce6643f3092-pinned-{nodiff,a6e50cb189eb44f7}
git -C $U merge-base pjl/pick_place_can-F01 $P; git -C $U diff $P pjl/pick_place_can-F01 | diff - $F/fix.diff; cmp $F/fix.diff $F/current.diff   # the pinned commit; all the same
git -C $U log -1 --format=fuller pjl/pick_place_can-F01   # author and committer as asked, no trailer
python3 sim/tools/run.py --upstream   # moved: false
diff $F/runs/pass1/fix.diff $F/fix.diff   # only the coupling and its test check removed
git apply --index fix.diff, plate_push_swap-F01.diff in $R/order, both orders   # same tree e1bd3cf4, equal to evidence/diffs/both.diff (reverse order needed git update-index --refresh, stale file times)
git fetch refs/pull/{855,868,878,888,892}/head into $R/order   # 892 = plate_push_swap-F01.diff; 855, 868, 888 apply on the fix, 878 conflicts in panda_gripper.xml
bash $R/q1.sh   # seeds 23, 24, 28 as is, fixed, current, both; simfoot, hold, measure: as the Corrector's; fixed = current hashes; as is matches the baseline
bash $R/q2.sh   # the next eight lines
$PY $F/evidence/scripts/side.py $R/key   # same as evidence/side.txt
$PY $F/runs/review/gen.py {A,B} "ENV|ROBOT|GRIPPER|FREQ|OPTS"   # 9 set-ups with the hand corrected, 4 without identical; a 14th named an environment that does not exist
bash $F/evidence/scripts/survey_all.sh A B $R/survey $PY   # same rows as fix.md, 14 identical
$RUN --seed 24 with kp1000, ramp02, native, no_delay; simfoot.py   # first three same as evidence/ablation.txt; no_delay: closing starts at 0.004 s
reset_open.py, grip_force.py, handover.py on A and B   # same as the Corrector's; hammer dropped in 1 of 20 before and after
playback.py on demos 24,28,35,52,60,100,150   # recorded XML: start 0.22-0.23 s, 155-261 mm/s, 7 of 7 succeed (6 of 7 before)
python3 pjl/flip.py --fresh --seeds 60-79 (never used before), then 20-39   # 5 of 20 (4 to failure, 1 to success), controls 0 of 40: flips; 7 of 20, controls 0 of 40: flips, per seed as evidence/flips.md
python3 pjl/flip.py --fresh --push fix --push both --seeds 0-59   # fix 14 to failure, 1 to success; both 15 and 1
black --check, isort --check on the 5 changed Python files   # clean
bash $R/part.sh {sample,new,envA,envB}   # my lock did not hold, the parts overlapped and tests were killed for memory (exit -9): sample, envA and envB are void and were repeated below
pytest test_coupled_fingers.py test_panda_gripper.py on the merged tree   # 25 N: PandaGripper fails, 5 pass; 60 N: 6 pass
bash $R/part.sh cost   # alone, after the others: pass +0.8 %, 30 runs, none open
bash $R/serial.sh   # one at a time. env_tests_few.py: with the fix 18 of 18; without 17 of 18, TwoArmLift-Sawyer killed for memory. New test: fails without the fix, passes with it. Sampled tests: changed none, two groups undecided
python3 $R/env_one.py A ...; python3 $R/rest.py   # TwoArmLift-Sawyer passes without the fix too; the undecided groups in smaller pieces: changed none. In all 24 random tests, the gripper tests and the action playback: same result before and after
ffmpeg contact sheet of $F/evidence/key.mp4   # seed 28: as is lifts the can, fixed leaves it in the bin; hashes of the video's runs equal mine
```
