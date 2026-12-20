# Fix review nut_assembly-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | The one model file covers every Panda-arm robot (Panda, PandaOmron, PandaDexRH, PandaDexLH) in every environment and controller; the limit has one source of truth (robot.py:572-574 reads actuator_ctrlrange); in my own runs on 6 configs the Corrector did not try, joint 5 is capped at 12.0 N m where demand exceeds it and trajectories are bit-identical where it does not (zero action, JOINT_POSITION, JOINT_TORQUE, Kinova3) | runs/review/gen.py, gen.sh, gen_summary.txt; notes.md; fix.md ## generality confirmed |
| F2 | yes | Scene: wall median 2.550 -> 2.535 s (-0.59 %), per seed -1.60..+1.19 %, RSS +0.06 % (10 seeds x 3 interleaved); 6 other configs incl. where the fix is active: wall -0.09..+1.15 %, RSS within +-0.31 % (6 repeats); far below the 5 % limit | runs/review/cost.sh, cost_summary.txt, gen_summary.txt |
| F3 | yes | The wrong number lives in the robot's model file; MuJoCo's ctrlrange clamp is documented intended behaviour and robosuite's core reads the limit correctly, so the model value is the fundamental level; it is a robot-specific value corrected to the maker's rating, not a global default | robot.py:572-574, controller.py:274; fix.md ## level confirmed; franka_description fer/joint_limits.yaml effort joint5 12.0 (fetched) |
| F4 | yes | Key measurement fixed: peak |tau5| 12.0 N m in 20/20 seeds (byte-identical to the Corrector's file), same hash via current.diff; tests identical before/after except the new test, which fails before and passes after; black/isort clean; key.mp4 rendered from the fix's run (logged model ctrlrange ±12); no warnings or instability per fix.md side effects | runs/review/key.sh, key.log, j5_stats_fixed.json, tests_before.log, tests_after.log; notes.md |
| F5 | yes | One number in the model file plus one small regression test; no knob, flag or gate; the condition where it acts is the existing clamp; joints 1-4 left as is with a stated reason (80 is below the 87 N m rating) | fix.diff; fix.md ## balance confirmed |

## outcome
approve
returned before: no

## checks_run
```bash
source macos.env
git -C pjl/fixes/runs/upstream merge-base pjl/nut_assembly-F01 5ce6643f3092639d08f7b0f90ed1c6a84f50552c   # = pinned commit; branch head 37d9b5f7
git -C pjl/fixes/runs/upstream diff 5ce6643f… pjl/nut_assembly-F01 > runs/review/branch.diff; diff vs fix.diff, current.diff   # identical (base.diff empty)
python3 sim/tools/run.py --upstream   # moved: false
bash pjl/fixes/nut_assembly-F01/runs/review/key.sh > runs/review/key.log   # seed 0: as is 17df5861 (baseline, 2 nuts); base+fix 7d7dcdb1; --base current.diff 7d7dcdb1; 20-seed fixed peak |tau5| 12.0 in 20/20, identical to evidence/j5_stats_fixed.json; as-is identical to the case's
bash pjl/fixes/nut_assembly-F01/runs/review/tests.sh   # before: robots 199p/52s, grippers 7p, composite 1f(GR1 mink)/47p/6s, all_envs 1p, determinism 1p, 2 scripts ok; after: same with robots 200p
PYTHONPATH=<pinned export> $PY runs/review/new_test.py   # AssertionError joint5 ctrlrange [-80,80] exceeds 12 Nm; on fix export: passes
pjl/fixes/runs/style-venv/bin/black --check -l 120 …/test_panda_torque_limits.py; isort --check-only --profile black -l 120   # clean
grep ctrlrange/torque_limits in sim/robosuite/robosuite/*.py; grep torq_j5 in robots/*/robot.xml   # one source (robot.py:572-574); only Panda's j5 at 80 outside its rating (XArm7 80 on all joints: other robot, out of scope)
bash pjl/fixes/nut_assembly-F01/runs/review/gen.sh 6 (+ CONFIGS=… reruns); python3 runs/review/gen_summary.py gen gen_summary.txt   # PandaDexLH/NutAssemblyRound/TwoArmPegInHole: 80 -> 12.0 N m when active, zero ep bit-identical; JOINT_POSITION, JOINT_TORQUE, Kinova3 bit-identical; wall -0.09..+1.15 %
bash pjl/fixes/nut_assembly-F01/runs/review/cost.sh 3   # scene wall 2.550 -> 2.535 s (-0.59 %), RSS +0.06 %, hashes stable
$PY: RL.Log(runs/fixed).model() actuator_ctrlrange torq_j5; ffmpeg -i evidence/key.mp4   # [-12, 12]; 8.02 s h264, diff_sha256 of runs/fixed = fix.diff
web fetch franka_description robots/fer/joint_limits.yaml   # effort 87,87,87,87,12,12,12
```
