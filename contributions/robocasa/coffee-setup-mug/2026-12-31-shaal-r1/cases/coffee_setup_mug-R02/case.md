# coffee_setup_mug-R02

## id
coffee_setup_mug-R02

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes coffee_setup_mug-F01, with robocasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e), MuJoCo 3.3.1

## scene
coffee_setup_mug: a Panda hand picks a mug from the counter by its handle and puts it under the coffee machine (RoboCasa CoffeeSetupMug)

## kind
wrong modeling + wrong parameter

## claim
The simulated Panda hand pinches a mug handle with about 6 N and never more than 20 N; the real hand holds with a set force of 30 to 70 N, so the simulated mug swings down or falls where 30 N keeps it.

## bug_location
robosuite/models/assets/grippers/panda_gripper.xml:10; robosuite/models/assets/grippers/panda_gripper.xml:11

## bug
Each finger motor is a position spring (kp 1000 N/m) cut at 20 N: the squeeze is 1 N per mm of finger opening (about 0.5 N per mm of object width), and no grip force is set anywhere.

## parts
- P1 | the force limit of each finger motor is 20 N, below the lowest force of the real hand | robosuite/models/assets/grippers/panda_gripper.xml:10 | kept
- P2 | the motor is a weak spring towards "closed", so the squeeze depends on the object's width: 5.8 N on this handle | robosuite/models/assets/grippers/panda_gripper.xml:10 | kept

## demo_correction
panda_gripper.xml:10-11: finger motor kp 1000 -> 10000 N/m and limit 20 -> 30 N, so the limit sets the squeeze for every object thicker than about 6 mm; lines 30 and 40: finger damping 100 -> 410 N s/m, only so that the stronger motor does not close faster (71 against 82 mm/s, measure_grip.json).
Only the bug: geometry, friction, masses, arm and controller stay as they are. kp and damping are the values of open PR 893; its delay and speed are not taken.
Only a demo: a real fix must settle the default force within 30-70 N, and whether the force becomes a setting of the hand.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 6, close camera, 4.4-7.4 s, 3 times slower: as is the mug swings down at lift-off, corrected it stays level
- key_poster.png | other | both | Q1 | frame of key.mp4 at 5.6 s of the run
- measure_grip.json | measurement | both | Q1,Q3 | seed 6, mug 0.353 kg: squeeze 5.8 / 28.5 N (motor of finger 1, median while held in the air); largest turn in the hand 57.9 / 4.0 deg; closing speed 82 / 71 mm/s
- measure_grip.npz | log | both | Q1 | the time series behind it
- measure_grip.py | code | none | Q1 | reads the logs
- force_width.json | measurement | both | Q1,Q4 | the hand alone on rigid boxes: as is 5.5 N at 10 mm, 10.5 N at 20 mm, 20 N from 40 mm; corrected 30 N from 10 mm
- force_width.py | code | none | Q4 | no scene, no controller
- grasp_geometry.json | measurement | corrected | Q4 | load torque 0.206 N m, mean friction arm 5.7 mm, least squeeze 9.1 N at the simulator's friction 2.0
- grasp_geometry.py | code | none | Q4 | geometry of the pinch
- frozen_arm.json | measurement | both | Q3,Q7 | no controller, arm frozen: own spring turns 39.7 deg in 1 s, 15 N 43.5, 20 N 7.9, 30 N 5.5, 70 N 6.0; also at friction 1.0 and at 0.259 kg
- frozen_arm.py | code | none | Q7 | the frozen-arm test
- source_lines.txt | code | none | Q4,Q6 | the lines that set the squeeze; no line on a grip force in the documentation
- source_lines.py | code | none | Q4 | collects those lines
- mug_mass.json | measurement | none | Q7 | from case R01: this mug's visible walls in ceramic weigh 0.259 kg (0.353 kg in this version)
- mug_mass.py | code | none | Q7 | volumes from the meshes
- settle.md | measurement | both | Q2 | first-third seeds 0-9: 20, 30 and 70 N change 4, 3 and 6 of 10; 30 and 70 N spoil no success
- flips.md | measurement | both | Q8 | flip test at 30 N on unused seeds
- flips_pooled.md | measurement | both | Q8 | the 30 N test pooled with seeds 0-9, on which the correction was settled
- flips_grip70.md | measurement | both | Q8 | the same at 70 N
- flips_pr893.md | measurement | both | Q3,Q8 | with open PR 893 as base, only the limit 20 -> 30 N
- flips_pr893_lim70_scout.md | measurement | both | Q3,Q8 | the same base, only the limit 20 -> 70 N, seeds 0-9 (the Scout's test)
- diffs/ | code | none | Q3 | the other corrections, the 5 % changes, PR 893 as base

## why_problem
Seed 6: squeeze 5.8 N on an 11.8 mm handle (measure_grip.json), against at least 30 N: 5.2 times too little. The ratio does not depend on the mug's weight or the friction.
For any object below 40 mm the squeeze follows the width (force_width.json); above 40 mm it is 20 N, still 1.5 times too little.

## why_reality
Franka Hand: continuous grasping force adjustable 30-70 N [S1]; measured at the fingertip 31.15 N at a 32 N command, and it "cannot apply forces below 30 N" [S2].
A published control program of a robot laboratory sends "close" as a grasp with 30 N [S3]; the maker's example uses 60 N [S4].

## sources
- S1 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | technical data table: "Grasping (continuous) force adjustable [N] 30-70", "Travel Speed (per finger) [mm/s] 50" | 30-70 N; 50 mm/s
- S2 | https://arxiv.org/pdf/2602.10013 | appendix A, Table V and "Comparison with the Franka Hand at high forces": force gauge at the fingertip, 10 repetitions | 32 N -> 31.15 +- 0.55 N; 35 N -> 33.94 +- 0.68 N; minimum 30 N
- S3 | https://github.com/UT-Austin-RPL/deoxys_control/blob/main/deoxys/deoxys/franka_interface/franka_interface.py | gripper_control: action >= 0 sends a grasp with "grasp_msg.force = 30.0" | 30 N
- S4 | https://github.com/frankarobotics/libfranka | include/franka/gripper.h: "force Grasping force in [N]"; examples/grasp_object.cpp: gripper.grasp(grasping_width, 0.1, 60) | force is an input; 60 N
- S5 | https://github.com/ARISE-Initiative/robosuite/pull/893 | open; description and diff: kp 1000 -> 10000, damping 100 -> 410, delay 0.2 s, "with the same 20 N force limit" | corrects P2, not P1
- S6 | https://github.com/droid-dataset/droid/blob/main/droid/franka/robot.py and https://github.com/facebookresearch/fairo (franka_hand_client.cpp) | goto(..., force=0.1) without a grasp flag ends in gripper.move(width, speed), which has no force | holding force not documented
- S7 | https://github.com/frankarobotics/libfranka/issues/136 and https://github.com/frankarobotics/franka_ros/issues/376 | users' reports: a 25 N grasp with default tolerances reached about 35 N, then fell to 5 N; 1 N and 5 N commands felt the same | the force is held only when the grasp succeeds

## strongest_objection
The manual does not say whether 30 N is per finger or the sum of both. If it is the sum, each pad gives 15-35 N, and at 15 N this mug slips too (frozen_arm.json: 43.5 deg); also, some laboratories send no grasp force at all [S6].
Answer: a gauge at the fingertip reads 31 N at a 32 N command [S2], which fits the per-finger reading. Under either reading the simulated 5.8 N is 2.6 to 12 times too low.

## flips
13 of 30 results change (2 success to failure, 11 failure to success); a harmless change flips 6 of 60: flips
Seeds: 20 to 39 of the scene and 10 to 19 of the variant with other kitchens and mugs (middle third, not used before). Spoiled successes looked at: target 29 ends 41.9 mm from the place (limit 40 mm); target 24: the handle stays caught on finger 1 while the hand opens.
pooled with target 0-9: 16 of 40 results change (2 success to failure, 14 failure to success); a harmless change flips 7 of 80: flips
with a 70 N squeeze (upper end of the real hand): 15 of 30 results change (2 success to failure, 13 failure to success); a harmless change flips 6 of 60: flips
with https://github.com/ARISE-Initiative/robosuite/pull/893 applied, only the limit 20 -> 30 N: 13 of 30 results change (0 success to failure, 13 failure to success); a harmless change flips 7 of 60: flips

## alternatives
- intended or documented behavior | the documentation or a comment would give the reason for a weak spring or for 20 N | no line on a grip force in docs or the hand's files; the Rethink gripper has the same 1000 N/m and 20 N (source_lines.txt) | refuted
- an artifact of this scene's controller rather than the simulator | with the arm frozen in the same grasp the mug would stay | it turns 39.7 deg in 1 s with the simulator's spring, 5.5 deg with 30 N (frozen_arm.json); the hand alone on a box gives the same weak force (force_width.json) | refuted
- the real system would do the same | the real hand would hold a thin handle with about 6 N | 30-70 N [S1], 31 N measured [S2], 30 N commanded in practice [S3] | refuted
- the mug is too heavy in this version | the mug would stay at the 0.259 kg of its walls in ceramic | 55.5 deg with the spring, 4.9 deg with 30 N (frozen_arm.json) | refuted
- the friction decides, not the squeeze | at another friction the squeeze would not matter | friction 1.0: 69.5 deg with the spring, 23.2 deg with 30 N, 12.0 deg with 70 N (frozen_arm.json) | refuted
- the correction acts through the closing motion | with the motion already corrected, the limit alone would change nothing | PR 893 as base, only the limit: 13 of 30 results change (30 N, flips_pr893.md); 9 of 10 (70 N, flips_pr893_lim70_scout.md) | refuted
- the scene flips at any touch | kp 5 % up or down would flip as many | 6 of 60, against 13 of 30 (flips.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/coffee_setup_mug-R02
$RUN --seed 6 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 6 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam close --t0 4.4 --t1 7.4 --slow 3 --labels "as is" "corrected"
ffmpeg -v error -y -ss 3.6 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$PY $CASE/evidence/measure_grip.py $CASE/evidence/measure_grip.json as_is=$CASE/runs/as_is corrected=$CASE/runs/corrected
$PY $CASE/evidence/grasp_geometry.py $CASE/runs/corrected $CASE/evidence/grasp_geometry.json 5.6
$PY $CASE/evidence/frozen_arm.py $CASE/runs/corrected $CASE/evidence/frozen_arm.json 5.6
$CLONE $CASE/runs/sim_corrected --base $CASE/base.diff
git -C $CASE/runs/sim_corrected apply "$PWD/$CASE/demo.diff"
$PY $CASE/evidence/force_width.py $CASE/runs/as_is $CASE/evidence/force_width.json corrected=$CASE/runs/sim_corrected/robosuite/models/assets/grippers/panda_gripper.xml
python3 $CASE/evidence/source_lines.py $CASE/evidence/source_lines.txt
$PY $CASE/evidence/mug_mass.py $CASE/evidence/mug_mass.json
python3 pjl/flip.py --out $CASE/runs/settle --base $CASE/base.diff --seeds 0-9 --push grip20=$CASE/evidence/diffs/grip_20N.diff --push grip30=$CASE/demo.diff --push grip70=$CASE/evidence/diffs/grip_70N.diff
cp -f $CASE/runs/settle/pushes.md $CASE/evidence/settle.md
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/grip_up.diff --harmless $CASE/evidence/diffs/grip_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips/flips.md $CASE/evidence/flips.md
python3 pjl/flip.py --all --out $CASE/runs/flips_pooled --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/grip_up.diff --harmless $CASE/evidence/diffs/grip_down.diff --scene "scene=python3 sim/tools/run.py@0-9,20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_pooled/flips.md $CASE/evidence/flips_pooled.md
python3 pjl/flip.py --out $CASE/runs/flips_grip70 --base $CASE/base.diff --fix $CASE/evidence/diffs/grip_70N.diff --harmless $CASE/evidence/diffs/grip_up.diff --harmless $CASE/evidence/diffs/grip_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_grip70/flips.md $CASE/evidence/flips_grip70.md
python3 pjl/flip.py --out $CASE/runs/flips_pr893 --base $CASE/evidence/diffs/base_pr893.diff --fix $CASE/evidence/diffs/p893_lim30.diff --harmless $CASE/evidence/diffs/p893_lim_up.diff --harmless $CASE/evidence/diffs/p893_lim_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_pr893/flips.md $CASE/evidence/flips_pr893.md
python3 pjl/flip.py --out $CASE/runs/flips_pr893_lim70 --base $CASE/evidence/diffs/base_pr893.diff --fix $CASE/evidence/diffs/p893_lim70.diff --harmless $CASE/evidence/diffs/p893_lim_up.diff --harmless $CASE/evidence/diffs/p893_lim_down.diff --seeds 0-9
cp -f $CASE/runs/flips_pr893_lim70/flips.md $CASE/evidence/flips_pr893_lim70_scout.md
```
