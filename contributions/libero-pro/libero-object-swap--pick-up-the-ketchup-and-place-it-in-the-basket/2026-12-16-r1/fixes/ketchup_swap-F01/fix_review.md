# Fix review ketchup_swap-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Every use of the Panda arm (robot.xml: Panda, PandaOmron, PandaDexRH/LH, LIBERO's OnTheGroundPanda/MountedPanda) and of PandaGripper on any arm gets Franka's data automatically; the generic default 5/(i+1) is untouched and still applies only where a model sets no armature (robot_model.py:75-80, set_joint_attribute force=False); other robots are bit-identical; the same placeholder class on Sawyer, Jaco, Tiago and Rethink grippers needs those robots' own data and is outside this case | runs/review/envs_summary.txt (my own probe my_env.py on 7 configs the Corrector did not run: Panda@RethinkGripper, Kinova3@PandaGripper, PandaDexLH, TwoArmHandover, NutAssemblyRound active, 0 warnings/NaN, robot drag 3.4–4.8 → ≤0.0003 N·m where only Panda parts are involved; Stack:IIWA, PickPlaceCan:UR5e hashes identical in 10/10 reps); grep of models/assets; fix.md ## generality |
| F2 | yes | Within 5 % everywhere: scene end-to-end paired −0.75 % [95 % CI −2.30, +3.21] over 80 interleaved pairs; per-step cost in an in-process A/B on 10 Panda configs −4.98 … +0.25 % (median −1.18 %) against a −1.09 % bias on an unchanged control; peak RSS unchanged | runs/review/cost_scene.txt (my_cost.py, 160 `$RUN --no-log` runs), runs/review/ab_summary.txt (my_ab.py, chain4.sh), runs/review/envs_summary.txt, long_summary.txt |
| F3 | yes | The cause is the Panda's own model data (no armature, so the generic default fills in; placeholder inertials that MuJoCo's documented fluid inertia-box model turns into metre-sized drag boxes); the engine behaves as documented, and the core default is not shown wrong for every robot and would not fix the inertials; the model files are where the cause lives | fix.md ## level (confirmed: robot_model.py:75-80,109-128; MuJoCo armature/fluid docs as cited and confirmed by the Judge S5, S6) |
| F4 | yes | Values equal Franka's official description (compiled masses, COMs, principal moments to ≤3e-12 rel.); armature = motor_inertia × gear² (0.6057/0.4625/0.2055); the products-of-inertia sign flip is right (own mesh integration: raw signs anti-correlate with every link's mesh, link4 raw violates the triangle inequality); key measurement reproduced (τ limit steps j2/j6 26/43 → 0/0, drag j6 1.60 → 0.0001 N·m, success kept); tests unchanged except the new test, which fails before and passes after; key.mp4 made with the fix | runs/review/my_sign_check.txt, my_gripper_frames.txt, my_compiled_check.txt, key/measurements.json, suite_*.log(.fails), newtest_*.log, notes.md ## Tests |
| F5 | yes | Numbers only in the two Panda model files plus one 33-line test; no knob, flag or code path; each addition over the demo (official instead of franka_ros inertials, sign flip, link0, pad at the pad centre) has a measured reason | fix.diff read line by line; fix.md ## balance |

## outcome
approve
returned before: no

## checks_run
```bash
git -C pjl/fixes/runs/upstream merge-base pjl/ketchup_swap-F01 5ce6643f3092639d08f7b0f90ed1c6a84f50552c   # 5ce6643f = pinned; branch = 1 commit 7355a6bc
git -C pjl/fixes/runs/upstream diff 5ce6643f pjl/ketchup_swap-F01 > runs/review/branch.diff; diff (no index lines) with fix.diff   # identical; fix.diff == current.diff; base.diff empty
python3 sim/tools/run.py --upstream   # moved false
diff -rq sim/exports/...-pinned-nodiff sim/exports/...-pinned-91b50c7827b22513   # only robot.xml, panda_gripper.xml, + tests/test_robots/test_panda_inertials.py
git clone --depth 1 https://github.com/frankarobotics/franka_description runs/review/franka_description   # HEAD 7aeeddc (2.9.0); dynamics.yaml and inertials.yaml values = fix.diff, products negated
runs/review/chain1.sh: $RUN --seed 0 --out R/as_is --base base.diff; ... --diff fix.diff (R/fixed); --base current.diff --no-log (R/current)   # bfd0331e (baseline) / 70efb029 / 70efb029 = fix.md
CAP=3G pjl/capped.sh $PY pjl/cases/ketchup_swap-R01/evidence/analyze.py R/as_is R/fixed R/key   # = fix.md ## correctness (limit steps 26/43 -> 0/0, drag j6 1.599 -> 0.0001, M_ii, track 19.31 -> 19.05 mm)
python3 R/my_sign_check.py sim/robosuite/robosuite/models/assets R/franka_description   # mesh vs yaml off-diag cos raw -1.00 (links 0-5), -0.62/-0.46 (6,7); link4 raw A+B-C -1.1e-3, negated +2.6e-3
python3 R/my_gripper_frames.py sim/robosuite/robosuite/models/assets   # hand COM 12.9 mm, fingers 3.8 mm from mesh centroid; hand axes order matches
PYTHONPATH=<fix export> $PY R/my_compiled_check.py franka_description   # compiled masses/COM/principal moments = Franka (<=3e-12 rel.); armature 0.6057x2, 0.4625x2, 0.2055x3
$PY rlr_log model() of F01 runs/fixed and case runs/as_is; ffprobe evidence/key.mp4   # key.mp4 from the fix log (armature 0.6057...) vs as-is (5...0.714), 241 frames 1280x480, 0.30 MB
R/chain2.sh step 1: $RUN --no-log seeds 0-9 x reps 1-4 interleaved; R/chain3.sh: reps 5-8; python3 R/my_cost.py R/cost   # 80 pairs: wall paired -0.75 % [-2.30,+3.21]; RSS -0.05 % [-0.26,+0.07]; one hash per seed/side; all succeed
R/chain2.sh step 2: CAP=4G capped.sh python3 R/my_driver.py <nodiff> <fix> R/envs.jsonl 10 250 (7 configs)   # 140 runs, 0 errors/warnings/NaN; inactive configs bit-identical; wall CIs at n=10 too wide (noise)
R/chain2.sh step 3: pytest tests/test_robots/test_panda_inertials.py on each export   # nodiff: 1 failed (link0 0.316 > 0.219 m); fix: 1 passed
R/chain2.sh step 4: full upstream suite (NUMBA_DISABLE_JIT=1, MUJOCO_GL=egl, CAP=6G) before/after   # 259 -> 260 passed, 3 failed, 58 skipped, 2 errors, identical failure lists; both hung at exit after summary, killed
pjl/fixes/runs/style-venv/bin/black --check / isort --check-only / flake8 --select=E9,F63,F7,F82 tests/test_robots/test_panda_inertials.py   # unchanged / clean
R/chain3.sh: my_driver.py 10 pairs x 1000 steps (Stack, Lift, TwoArmHandover with Panda)   # paired wall -3.5/+3.5/+3.7 %, CIs +-8-10 %: machine noise
R/chain4.sh: PYTHONPATH=<nodiff> capped $PY R/my_ab.py <fix export> ENV ROBOTS 1000 SEED (10 Panda configs + Lift IIWA, seeds 0-2)   # per-step Panda -4.98..+0.25 % (median -1.18), control -1.09 %; 0 warnings
```
