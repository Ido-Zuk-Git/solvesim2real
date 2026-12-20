# nut_assembly-R01

## id
nut_assembly-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
nut_assembly: a Franka Panda picks a square and a round nut and drops them over matching pegs (seed 0, 20.65 s)

## kind
wrong parameter

## claim
The simulated Panda's wrist joint 5 may push with up to 80 N·m, but the real joint is limited to 12 N·m; in this scene it uses up to 73 N·m.

## bug_location
robosuite/models/assets/robots/panda/robot.xml:10

## bug
The joint-5 torque actuator has ctrlrange ±80 N·m (copied from the large joints 1–4) instead of the Franka value ±12 N·m that joints 6 and 7 already use.

## parts
- P1 | joint-5 motor ctrlrange ±80 N·m; Franka specifies ±12 N·m for joints 5–7 | robosuite/models/assets/robots/panda/robot.xml:10 | kept
- P2 | generic armature 5/(i+1) kg·m² (joint 5: 1.0) inflates the torque the controller demands | robosuite/models/robots/robot_model.py:79 | dropped: already the subject of open upstream PR #878 [S7] (Franka's reflected rotor inertia, joint 5 0.2055 kg·m² [S4]), which leaves the joint-5 limit untouched; with that armature joint 5 still exceeds 12 N·m in 20/20 seeds (j5_summary.txt), so P1 stands on its own
- P3 | no torque-rate limit (1000 N·m/s) | robosuite/controllers/parts/arm/osc.py | dropped: the 1000 N·m/s limit [S1][S8] is a check of Franka's command interface (libfranka), not a physical property of the arm; robosuite does not emulate that interface

## demo_correction
Changes one number: the joint-5 motor ctrlrange in robosuite/models/assets/robots/panda/robot.xml:10 from ±80 to ±12 N·m, the value Franka publishes and that joints 6 and 7 already use.
Only the bug: no other joint, inertia, gain or the scene changes. Only a demo: a real fix should also settle joints 1–4 (80 here, 87 at Franka) and whether to take the limit from Franka's joint_limits file for every Panda variant.

## evidence
- key.mp4 | video | both | Q1,Q2 | wide camera, 0–8 s real time: as is lifts the square nut at 3.5 s; corrected arm, its wrist limited to 12 N·m, lags from t = 0.05 s and misses the nut (nut max height 1.007 m vs 0.890 m = never lifted; j5_seed0.txt)
- j5_seed0_tau.svg | plot | both | Q1,Q3 | joint-5 torque 0–1 s, seed 0: as is starts at −72.98 N·m and stays below −12 N·m to 0.098 s; corrected held at −12.00 N·m for 0–0.148 s, then at the limit only in short spells (longest 0.600–0.760 s; j5_seed0.txt)
- j5_seed0_q.svg | plot | both | Q1 | joint-5 angle 0–1 s: −0.252 rad (as is) vs −0.027 rad (corrected) at 0.5 s
- j5_seed0.txt | measurement | both | Q1,Q3 | the numbers of the two plots and the end-effector / nut positions at 0.5, 3.48, 5.86 s
- j5_stats_as_is.json | measurement | as-is | Q1,Q3 | 20 seeds: peak |τ5| 30.2/57.2/80.0 N·m (min/median/max), >12 N·m in 20/20, 6 seeds reach the 80 N·m cap; after t = 0.5 s still 22.0/30.1/35.7 N·m
- j5_stats_corrected.json | measurement | corrected | Q5 | 20 seeds: peak |τ5| exactly 12.0 N·m; 6/20 seeds still succeed (open-loop inputs)
- j5_stats_armature_franka.json | measurement | none | Q4 | Franka armature only (PR #878 values), limit 80: peak |τ5| 20.1/35.0/80.0 N·m, >12 N·m in 20/20
- j5_stats_armature_franka_plus_limit.json | measurement | none | Q4 | Franka armature and the 12 N·m limit: peak exactly 12.0
- j5_stats_pr878_inertials.json | measurement | none | Q4 | PR #878's link inertials and armature [S7], limit 80 (side diff runs/pr878_inertials.diff, the Judge's test re-run, identical): peak |τ5| 3.3/12.2/80.0 N·m, >12 N·m in 11/20; start-up peaks 12.1–19.8 N·m in 5 seeds; 4 seeds at 80 N·m at t = 13.3–15.1 s (path off course, 0/20 succeed)
- j5_stats_pr878_inertials_plus_limit.json | measurement | none | Q4 | the same with the 12 N·m limit: peak ≤ 12.0 N·m
- j5_summary.txt | measurement | both | Q3,Q4 | summary of the six j5_stats files
- fig1.txt, fig1_side.svg, fig1_top.svg, fig1_axis.svg | measurement | as-is | Q1 | Figure 1 (a)–(c) to scale: body positions, joint centres and joint-5 axis (0.335, −0.009, −0.942) of seed 0 at t = 0, from logged qpos through the run's compiled model
- fig1.py | code | none | Q1 | writes the Figure 1 insets and fig1.txt
- generality.json | measurement | as-is | Q6 | five robosuite environments (Lift, Stack, PickPlaceCan, Door, NutAssemblySquare), default controller: one full-scale yaw command gives |τ5| 14.1–19.1 N·m; zero command 0.0
- j5_stats.py | code | none | Q3 | the per-seed joint-5 statistics script
- generality.py | code | none | Q6 | the other-environments probe
- plot_j5.py | code | none | Q1 | the plots and j5_seed0.txt
- j5_summary.py | code | none | Q3 | writes j5_summary.txt

## why_problem
Simulated |τ5| reaches 72.98 N·m at t = 0 (seed 0) and exceeds 12 N·m in all 20 seeds, median peak 57.2 N·m, median 0.41 s above 12 N·m (j5_summary.txt).
Expected: |τ5| ≤ 12 N·m [S1][S3]; robosuite applies the actuator ctrlrange as the clip (robot.py:573–574, controller.py:274), so 80 N·m is what the joint can give.

## why_reality
Franka's joint-space limits table gives the maximum joint torque τj max = 87, 87, 87, 87, 12, 12, 12 N·m for the Panda (FER) and the FR3, listed under "recommended conditions" (the maker's rating; only the torque-rate limit is a "necessary condition") [S1]; Franka's description files give joint-5 effort 12.0 N·m [S2][S3].
Joint 5 has the smaller drive: gear ratio 80 vs 120 for joints 1–4 [S4]; MuJoCo Menagerie's Panda sets forcerange ±12 on actuator 5 [S5].

## sources
- S1 | https://frankarobotics.github.io/docs/robot_specifications.html | "Limits for Franka Emika Robot (FER)" and "Limits for Franka Research 3 (FR3)", Joint-space limits table, rows τj max (under "recommended conditions") and dτj max ("necessary condition") | τmax joints 1–7: 87, 87, 87, 87, 12, 12, 12 N·m; dτmax 1000 N·m/s (both robots)
- S2 | https://raw.githubusercontent.com/frankaemika/franka_ros/develop/franka_description/robots/panda/joint_limits.yaml | joint5 entry | effort 12.0 (joints 1–4: 87.0; 6–7: 12.0)
- S3 | https://raw.githubusercontent.com/frankarobotics/franka_description/main/robots/fer/joint_limits.yaml | joint5 entry | effort 12.0, velocity 2.61
- S4 | https://raw.githubusercontent.com/frankarobotics/franka_description/main/robots/fer/dynamics.yaml | per-joint motor_inertia and gear_ratio | joint 5: motor_inertia 3.211626e-5 kg·m², gear_ratio 80 (joints 1–4: 120); reflected inertia 3.211626e-5 × 80² = 0.2055 kg·m²
- S5 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/panda.xml | actuator5–7 and default class panda | forcerange −12 12 on actuators 5–7, −87 87 default (1–4)
- S6 | https://github.com/ARISE-Initiative/robosuite/issues/853 | issue text, last paragraph | asks whether joint 5's ±80 N·m (vs ±12 N·m in the Franka spec) is intentional; open, no maintainer reply seen
- S7 | https://github.com/ARISE-Initiative/robosuite/pull/878 | description and files | sets Panda armature from Franka dynamics.yaml (joint 5: 0.2055) and link inertials from Franka's description; "the joint-5 torque limit raised there is not touched"; open
- S8 | https://raw.githubusercontent.com/frankaemika/libfranka/master/include/franka/rate_limiting.h | kMaxTorqueRate | 1000 − 1e-3 N·m/s per joint (command interface)

## strongest_objection
The corrected scene fails 14 of 20 seeds (6/20 succeed, 14/40 nuts; j5_stats_corrected.json), so the change "breaks" the task.
Answer: the inputs are open loop, recorded on the as-is model; any change of arm dynamics moves the path (the Franka armature alone, limit 80: 0/20 succeed). The success count is not evidence for or against the bug.
Second objection: most of the 73 N·m comes from robosuite's placeholder inertias; with PR #878's inertials and armature the median peak is 12.2 N·m (j5_stats_pr878_inertials.json). Answer: the limit is still exceeded in 11/20 seeds (start-up peaks to 19.8 N·m), so the size of the excess depends on the inertias, but the 80 N·m limit is wrong with either.

## alternatives
- intended or documented behavior | a doc, comment or issue reply giving 80 N·m for joint 5 | robot.xml:5 comment says "Physical limits of the actuator"; joints 6–7 in the same file use 12; robosuite docs (robots page) give no value; issue #853 asks and has no reply [S6]; PR #878 leaves it open [S7] | refuted
- an artifact of this scene/controller/recording rather than the simulator | the excess only at the scripted first command, or only in this scene | after t = 0.5 s all 20 seeds still exceed 12 N·m (min peak 22.0 N·m, j5_summary.txt); five other robosuite environments with robosuite's default controller exceed 12 N·m on a single full-scale yaw command (14.1–19.1 N·m, generality.json) | refuted
- the real system would do the same | the real joint 5 able to give > 12 N·m | Franka: τmax joint 5 = 12 N·m for FER and FR3 [S1][S2][S3]; smaller drive, gear 80 [S4] | refuted
- the 80 N·m only compensates the inflated armature (P2) | with Franka's armature, |τ5| ≤ 12 N·m | Franka armature 0.2055 kg·m², limit 80: peak 20.1/35.0/80.0 N·m, > 12 N·m in 20/20 seeds (j5_stats_armature_franka.json) | refuted
- the excess only comes from robosuite's placeholder link inertias and armature together | with PR #878's inertials and armature [S7], |τ5| ≤ 12 N·m | peak 3.3/12.2/80.0 N·m, > 12 N·m in 11/20 seeds, start-up peaks 12.1–19.8 N·m (5 seeds), 4 seeds at 80 N·m late (t = 13.3–15.1 s, path off course) (j5_stats_pr878_inertials.json); the size of the excess depends on the inertias (median 57.2 → 12.2 N·m), the limit is exceeded with either | refuted
- 80 N·m belongs to another Panda variant | a variant with joint 5 above 12 N·m | S1 lists 12 N·m for both FER and FR3; Menagerie Panda 12 [S5] | refuted
- the ctrlrange is not the limit actually applied | corrected run still above 12 N·m | robosuite clips torques to actuator ctrlrange (robots/robot.py:573–574 read actuator_ctrlrange; controllers/parts/controller.py:274 clips); corrected peak exactly 12.0 N·m in 20/20 seeds (j5_stats_corrected.json) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands (after: source macos.env)
CASE=pjl/cases/nut_assembly-R01
SEEDS="0 1 3 4 6 7 8 10 11 13 14 15 17 18 19 20 21 22 24 25"
$RUN --seed 0 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 0 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam wide --t0 0 --t1 8 --labels "as is" "corrected"
$PJL_FFMPEG -y -ss 4.5 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$PY $CASE/evidence/plot_j5.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/j5_seed0
$PY $CASE/evidence/fig1.py $CASE/runs/as_is $CASE/evidence/fig1
# 20-seed statistics, six versions (side diffs runs/armature_franka*.diff: Franka armature from [S4]; runs/pr878_inertials*.diff: PR #878's inertials and armature [S7]; each with and without the 12 N·m limit)
for v in as_is:none corrected:$CASE/demo.diff armature_franka:$CASE/runs/armature_franka.diff armature_franka_plus_limit:$CASE/runs/armature_franka_plus_limit.diff pr878_inertials:$CASE/runs/pr878_inertials.diff pr878_inertials_plus_limit:$CASE/runs/pr878_inertials_plus_limit.diff; do
  n=${v%%:*}; d=${v#*:}
  if [ "$d" = none ]; then $RUN --seed 0 --out $CASE/runs/exp_$n --base $CASE/base.diff --no-log; else $RUN --seed 0 --out $CASE/runs/exp_$n --base $CASE/base.diff --diff $d --no-log; fi
  E=$($PY -c "import json;print(json.load(open('$CASE/runs/exp_$n/run.json'))['export'])")
  PYTHONPATH=$E:cases/nut_assembly pjl/capped.sh $PY $CASE/evidence/j5_stats.py $CASE/evidence/j5_stats_$n.json $SEEDS
done
python3 $CASE/evidence/j5_summary.py $CASE/evidence $CASE/evidence/j5_summary.txt
E=$($PY -c "import json;print(json.load(open('$CASE/runs/exp_as_is/run.json'))['export'])")
PYTHONPATH=$E pjl/capped.sh $PY $CASE/evidence/generality.py $CASE/evidence/generality.json
```
