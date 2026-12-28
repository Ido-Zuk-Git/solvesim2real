# plate_push_swap-R01

## id
plate_push_swap-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
plate_push_swap: a Franka Panda pushes a plate with its open fingers over a table into a region in front of a stove (LIBERO-PRO, libero_goal_swap)

## kind
absent physics

## claim
In the simulated Panda hand a plate pushes one finger shut while the other stays open; in the real hand one motor moves both fingers together, so this cannot happen.

## bug_location
robosuite/models/assets/grippers/panda_gripper.xml:10; robosuite/models/assets/grippers/panda_gripper.xml:11; robosuite/models/assets/grippers/panda_gripper.xml:30; robosuite/models/assets/grippers/panda_gripper.xml:40

## bug
The model has two finger joints with two separate motors and no equality constraint (or tendon) that links them.

## parts
none

## demo_correction
Adds one joint equality, finger_joint1 = -finger_joint2, to panda_gripper.xml (after line 49); its stiffness values are those of MuJoCo Menagerie's hand [S3].
Only the bug: motors, limits, friction, inertia and the arm are unchanged.
Only a demo: a real fix must settle the motor force of the linked pair (now 2 x 20 N; the real resistance of the open hand is unpublished) and check other hands with two free finger motors (rethink_gripper.xml, robotiq_gripper_85.xml, robotiq_gripper_140.xml; not tested here).

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 25, 3.0-6.6 s, 2x slower: as is finger 1 folds to 9.1 mm while finger 2 stays at 40.2 mm; corrected both at 32.7 mm (6.4 s)
- fingers.json | measurement | both | Q1,Q2,Q3 | largest finger gap in the push 31.3 mm as is, 0.09 mm corrected; motor 1 at its 20 N limit 76 % / 0 % of the push (fingers.py)
- moment_as_is.json | measurement | as-is | Q1,Q4 | 6.4 s: push on finger 1 21.24 N, motor 20 N, predicted 21.21 N (moment.py)
- moment_corrected.json | measurement | corrected | Q2,Q3 | 6.4 s: openings 32.71 / 32.72 mm, predicted 32.5 +- 1 mm (moment.py)
- flips.md | measurement | both | Q8 | seeds 0-33: 8 of 34 results change, all failure to success (for the later seeds see flips_seeds_34_49.md); harmless change 5 of 68
- flips_middle_third.md | measurement | both | Q8 | seeds 17-33 alone, the first test: 3 of 17 against 5 of 34, unclear
- flips_object.md | measurement | both | Q8 | object variant, seeds 7-13: 0 of 7, unclear
- flip_plan.md | other | none | Q8 | the plan for the extension, written after the first verdict and before the added runs
- force_limit.md | measurement | corrected | Q3,Q7 | seeds 0-15: link 5 flips; link with halved motors (20 N in total) 4 flips
- demos.json | measurement | as-is | Q7 | all 50 published demonstrations have a finger gap above 10 mm; median of the largest gap 31.7 mm (demos.py)
- pr878.md | measurement | both | Q7,Q8 | with pull request 878: which arm gains succeed, and what the link changes there
- fingers_pr878.json | measurement | as-is | Q7 | with pull request 878 and kp 600 the finger gap still reaches 41.8 mm (seed 25)
- lag.json | measurement | both | Q1,Q3 | seed 25: hand centre to plate centre 34.7 mm as is, 25.7 mm corrected at 4.4 s; 54.5 / 44.2 mm at 6.4 s; plate moves 42.3 / 103.1 mm from 3.6 to 4.4 s (lag.py)
- flips_seeds_34_49.md | measurement | both | Q8 | the Judge's run on seeds 34-49: 5 of 16 results change (3 failure to success; 35 and 45 success to failure); harmless change 2 of 32
- drive_probe.md | measurement | both | Q3,Q7 | the Judge's probe on 7 failing seeds: no link but 40 N and 2000 N/m per finger 0 of 7 succeed; link with 5 N and 250 N/m per finger 5 of 7
- couplings.md | code | none | Q6 | what each gripper model's equalities tie: only xarm7 ties its two finger drives; jaco, robotiq_140, robotiq_s tie joints within a finger (robotiq_s also the scissor joints); panda, rethink, robotiq_85 have none (couplings.py)

## why_problem
Finger gap |q1 - q2|: simulated up to 31.3 mm (seed 25, fingers.json; > 5 mm in 90 % of the push), expected 0 [S1, S2].
Finger 1 is held only by its own motor, at its 20 N limit; the same pushes would load a linked pair with 7.9 N per motor (moment_as_is.json).

## why_reality
Franka's patent application: one electric motor drives both jaws through one output train, advantageously a toothed belt, so that they move together towards or away from each other [S1]. It does not name the product.
Franka's own description makes finger 2 a mimic of finger 1 [S2]; its driver reports one width [S4]; Menagerie links the joints [S3].

## sources
- S1 | https://patents.google.com/patent/WO2020193339A1/en | Franka Emika GmbH, WO 2020/193339 A1 (inventors Rokahr, Spenninger), figure description and passage on the output train; German original "gemeinsam entweder aufeinander zu oder voneinander wegbewegen", "Zahnriemen" | one motor, toothed belt, both jaws move together: gap 0
- S2 | https://raw.githubusercontent.com/frankarobotics/franka_description/main/end_effectors/common/franka_hand.xacro | finger_joint2: mimic joint finger_joint1, limits 0 to 0.04 m; also https://raw.githubusercontent.com/frankarobotics/franka_ros/develop/franka_gazebo/src/franka_gripper_sim.cpp, update(): in the idle and holding states each finger tracks the other | q1 = q2
- S3 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/hand.xml | equality joint finger_joint1 / finger_joint2, solref 0.005 1, solimp 0.95 0.99 0.001; tendon "split" | constraint and its stiffness
- S4 | https://raw.githubusercontent.com/frankarobotics/libfranka/main/include/franka/gripper_state.h | struct GripperState: "Current gripper opening width", one number | one degree of freedom
- S5 | https://download.franka.de/documents/220010_Product%20Manual%20Franka%20Hand_1.0_EN.pdf | technical data: grasping (continuous) force adjustable 30-70 N, travel span 80 mm, travel speed per finger 50 mm/s | 30-70 N; no value for the resistance of the open hand
- S6 | https://github.com/ARISE-Initiative/robosuite/issues | issues and pull requests searched (gripper with mimic, equality, symmetric, independently, finger_joint1): none about the Panda's fingers; pull request 878 (https://github.com/ARISE-Initiative/robosuite/pull/878) changes inertias only | not known, not fixed upstream

## strongest_objection
The flips depend on another defect. With pull request 878 (real arm inertia) the unchanged control fails seeds 0-9 with or without the link; with arm gain kp 600 all 34 seeds succeed with or without it; with kp 450 2 of 17 change against 3 of 34 harmless (unclear).
Answer: 878 is open and not in the current version, on which 8 of 34 change; and it does not touch the bug: the gap still reaches 41.8 mm. But once 878 is merged, this scene no longer shows an effect on success.
Also: seeds 17-33 alone are `unclear` (3 of 17 against 5 of 34); seeds 34-49 do flip (5 of 16 against 2 of 32), but 2 of the 5 are lost successes (35, 45), a net gain of one.

## flips
8 of 34 results change (0 success to failure, 8 failure to success); a harmless change flips 5 of 68: flips

## alternatives
- intended or documented behavior | a statement in robosuite, or the same choice in its other grippers | the same omission does occur (rethink, robotiq_85, robotiq_140: two finger motors, no tie; couplings.md), but no statement of intent in documentation, file history or tracker [S6]; the Panda takes one gripper command and has one real motor [S1]; xarm7 in the same folder ties its two finger drives | refuted
- an artifact of this scene's controller rather than the simulator | equal openings when someone else drives the arm | 50 of 50 published demonstrations have a gap above 10 mm, median 31.7 mm (demos.json) | refuted
- the real system would do the same | two drives, or two reported openings | one motor and belt for both jaws [S1], mimic joint [S2], one width [S4] | refuted
- the finger motors are only too weak and the link itself does not matter | no flips from a link that does not raise the total motor force | link with halved motors (20 N in total): 4 of 16 flip, against 5 at full force (force_limit.md); 7 failing seeds: no link but 40 N and 2000 N/m per finger 0 of 7 succeed, link with 5 N and 250 N/m per finger 5 of 7 (drive_probe.md) | refuted
- the scene flips at any touch | as many flips from a harmless 5 % change | seeds 0-33: 8 of 34 against 5 of 68, Fisher p = 0.026 (flips.md); seeds 17-33 alone are unclear, p = 0.54 (flips_middle_third.md); seeds 34-49: 5 of 16 against 2 of 32, p = 0.033 (flips_seeds_34_49.md) | refuted
- the correction does something no real system can | a force balance that does not close (lost successes are no sign: a true correction may spoil a result; 0 lost on seeds 0-33, 2 on 34-49) | linked balance closes to 0.52 N within the 2 N rail friction (moment_corrected.json) | refuted
- the arm's wrong inertia (pull request 878) causes it | equal openings once it is corrected | gap still up to 41.8 mm with 878 and kp 600 (fingers_pr878.json); its effect on the results is in strongest_objection | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/plate_push_swap-R01; D=$CASE/evidence/diffs; E=$CASE/evidence
$RUN --seed 25 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 25 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 2.8 --t1 6.6 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam close --t0 3.0 --t1 6.6 --slow 2 --labels "as is" "corrected"
$PY $E/fingers.py $CASE/runs/as_is $CASE/runs/corrected --series --out $CASE/evidence/fingers.json
$PY $E/moment.py $CASE/runs/as_is 6.4 --out $CASE/evidence/moment_as_is.json
$PY $E/moment.py $CASE/runs/corrected 6.4 --out $CASE/evidence/moment_corrected.json
$PY $E/demos.py sim/src/demos50.npz --out $CASE/evidence/demos.json
H="--harmless $D/fing_up.diff --harmless $D/fing_dn.diff"
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 17-33 --all          # flips_middle_third.md
python3 pjl/flip.py --out $CASE/runs/flips_object --base $CASE/base.diff --scene "object=$RUN --variant object" --fix $CASE/demo.diff $H --seeds 7-13 --all   # flips_object.md
python3 pjl/flip.py --out $CASE/runs/flips_all --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 0-33 --all       # flips.md
python3 pjl/flip.py --out $CASE/runs/settle --base $CASE/base.diff --push link=$CASE/demo.diff --push link_half=$D/link_half.diff --seeds 0-15   # force_limit.md
# with pull request 878 (pr878.md, fingers_pr878.json)
python3 pjl/flip.py --out $CASE/runs/p878_plain --base $CASE/base.diff --push pr878=$D/pr878.diff --push pr878_link=$D/pr878_couple.diff --seeds 0-9
python3 pjl/flip.py --out $CASE/runs/p878_gain --base $CASE/base.diff --push kp300=$D/p878_kp300.diff --push kp600=$D/p878_kp600.diff --push kp1200=$D/p878_kp1200.diff --seeds 0-7
python3 pjl/flip.py --out $CASE/runs/flips878_450 --base $D/p878_kp450.diff --fix $CASE/demo.diff $H --seeds 0-16 --all
python3 pjl/flip.py --out $CASE/runs/flips878_600 --base $D/p878_kp600.diff --push link=$CASE/demo.diff --seeds 0-33
python3 pjl/flip.py --out $CASE/runs/obj878 --base $CASE/base.diff --scene "object=$RUN --variant object" --push link=$CASE/demo.diff --push pr878=$D/pr878.diff --push pr878_link=$D/pr878_couple.diff --seeds 0-6
$RUN --seed 25 --out $CASE/runs/s25/p878 --base $D/p878_kp600.diff
$PY $E/fingers.py $CASE/runs/s25/p878 --out $CASE/evidence/fingers_pr878.json
python3 $E/couplings.py sim/robosuite/robosuite/models/assets/grippers --out $CASE/evidence/couplings.md
python3 $E/lag.py $CASE/evidence/fingers.json --out $CASE/evidence/lag.json
python3 pjl/flip.py --out $CASE/runs/flips_34_49 --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 34-49 --all   # flips_seeds_34_49.md
python3 pjl/flip.py --out $CASE/runs/probe --base $CASE/base.diff --push link_quarter=$D/link_quarter.diff --push free_40N=$D/free_40N.diff --seeds 4,9,12,13,14,25,28   # drive_probe.md
ffmpeg -y -ss 6.8 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
python3 $E/build_page.py $CASE --out $CASE/explanation.html
```
