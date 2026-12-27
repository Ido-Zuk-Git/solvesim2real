# Fix plate_push_swap-F01

## case
plate_push_swap-R01, no separate parts: a push on one finger of the Panda hand folds that finger alone, because the model has two finger motors and nothing that ties the fingers; the real hand has one motor for both.
BASE yes: `demo.diff` is the starting point. Its line for the Panda is kept as it is (seed 25: same state hash `185e258feca1dee8`). The fix adds the same tie to the three other hands with the same omission, and a test.

## level
Cause: the gripper model files give the two jaws of a one-motor hand two independent actuators and no constraint between them. The missing part is a mechanical part of the hand (belt, rack or gears), so it belongs in the hand's model file.
- engine | nothing to fix. MuJoCo simulates two unconnected joints as unconnected, and offers `equality/joint` ("constrains the position or angle of one joint to be a quartic polynomial of another joint", https://mujoco.readthedocs.io/en/stable/XMLreference.html#equality-joint) for exactly this | not chosen: documented, intended behaviour
- simulator core | let `GripperModel` tie the joints by itself when a gripper takes one action but has two actuators | feasible, not chosen: the core would have to guess the pair, sign and ratio, and the guess is wrong for hands that take one action but have separate motors (JacoThreeFingerGripper: 3 actuators; RobotiqThreeFingerGripper: 4)
- model files | **chosen**: one joint equality in each of the four models where it is missing. robosuite already does this in `xarm7_gripper.xml:132`
- model files, second design | one actuator on a tendon over both fingers plus the equality, as in MuJoCo Menagerie's hand | feasible, not chosen: it changes the number of actuators and with it the control vector, `format_action` and `current_action`, and needs new gains; the behaviour asked for needs only the equality
- special case | a tie set by the environment or the scene | not chosen: patches the symptom per scene

This is absent physics in four model files, not a parameter or default: no option is introduced and no global setting changes.

## patch
Branch `pjl/plate_push_swap-F01` in `pjl/fixes/runs/upstream`, commit 8ff14376a6c2e2af527df1e1bc519ecf3d7424d7, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. The commit's author is a placeholder (`PJL Corrector <pjl@localhost>`), because no git identity is configured here: set the real author before sending.
```diff
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb94634..ded7ddf 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -47,6 +47,10 @@
             </body>
         </body>
     </worldbody>
+    <equality>
+        <!-- One motor drives both fingers, so they always move together -->
+        <joint joint1="finger_joint1" joint2="finger_joint2" polycoef="0 -1 0 0 0" solref="0.005 1" solimp="0.95 0.99 0.001"/>
+    </equality>
     <sensor>
         <force name="force_ee" site="ft_frame"/>
         <torque name="torque_ee" site="ft_frame"/>
diff --git a/robosuite/models/assets/grippers/rethink_gripper.xml b/robosuite/models/assets/grippers/rethink_gripper.xml
index 072542a..fee9502 100644
--- a/robosuite/models/assets/grippers/rethink_gripper.xml
+++ b/robosuite/models/assets/grippers/rethink_gripper.xml
@@ -66,6 +66,10 @@
             </body>
         </body>
     </worldbody>
+    <equality>
+        <!-- One motor drives both fingers, so they always move together -->
+        <joint joint1="r_finger_joint" joint2="l_finger_joint" polycoef="0 -1 0 0 0" solref="0.005 1" solimp="0.95 0.99 0.001"/>
+    </equality>
     <sensor>
         <force name="force_ee" site="ft_frame"/>
         <torque name="torque_ee" site="ft_frame"/>
diff --git a/robosuite/models/assets/grippers/robotiq_gripper_140.xml b/robosuite/models/assets/grippers/robotiq_gripper_140.xml
index e6b7d79..d0206bc 100644
--- a/robosuite/models/assets/grippers/robotiq_gripper_140.xml
+++ b/robosuite/models/assets/grippers/robotiq_gripper_140.xml
@@ -41,6 +41,9 @@
 
         <tendon name="finger1_12_cpl" 	tendon1="finger1_12_cpl"/>
 		<tendon name="finger1_23_cpl" 	tendon1="finger1_23_cpl"/>
+
+		<!-- One motor drives both fingers, so they always move together -->
+		<joint joint1="finger_joint" joint2="right_outer_knuckle_joint" polycoef="0 -1 0 0 0" solref="0.005 1" solimp="0.95 0.99 0.001"/>
 	</equality>
     <actuator>
         <position name='finger_1' ctrllimited="true" kp="20" joint='finger_joint' ctrlrange='0 0.7'/>
diff --git a/robosuite/models/assets/grippers/robotiq_gripper_85.xml b/robosuite/models/assets/grippers/robotiq_gripper_85.xml
index 217e34d..8551e67 100644
--- a/robosuite/models/assets/grippers/robotiq_gripper_85.xml
+++ b/robosuite/models/assets/grippers/robotiq_gripper_85.xml
@@ -96,6 +96,10 @@
             </body>
         </body>
     </worldbody>
+    <equality>
+        <!-- One motor drives both fingers, so they always move together -->
+        <joint joint1="finger_joint" joint2="right_outer_knuckle_joint" polycoef="0 1 0 0 0" solref="0.005 1" solimp="0.95 0.99 0.001"/>
+    </equality>
     <sensor>
         <force name="force_ee" site="ft_frame"/>
         <torque name="torque_ee" site="ft_frame"/>
diff --git a/tests/test_grippers/test_coupled_fingers.py b/tests/test_grippers/test_coupled_fingers.py
new file mode 100644
index 0000000..e869975
--- /dev/null
+++ b/tests/test_grippers/test_coupled_fingers.py
@@ -0,0 +1,37 @@
+"""
+Tests that the two fingers of grippers with a single motor move together, also when only one of them is pushed
+"""
+import numpy as np
+import pytest
+
+from robosuite.models.grippers import GRIPPER_MAPPING, GripperTester
+
+
+@pytest.mark.parametrize(
+    "gripper_name, push",  # push: force (N) or torque (Nm) on one finger
+    [("PandaGripper", 25), ("RethinkGripper", 25), ("Robotiq85Gripper", 3), ("Robotiq140Gripper", 3)],
+)
+def test_coupled_fingers(gripper_name, push):
+    gripper = GRIPPER_MAPPING[gripper_name]()
+    tester = GripperTester(
+        gripper=gripper, pos="0 0 0.5", quat="0 0 1 0", gripper_low_pos=0, gripper_high_pos=0.01, render=False
+    )
+    tester.start_simulation()
+    model, data = tester.sim.model, tester.sim.data
+    joints = [model.actuator_trnid[i, 0] for i in tester.gripper_actuator_ids]
+    qpos, qvel = model.jnt_qposadr[joints], model.jnt_dofadr[joints]
+    closing = np.sign(gripper.format_action(np.array([1])))
+
+    # open the gripper, then push one finger in the closing direction
+    tester.gripper_is_closed = False
+    for _ in range(500):
+        tester.step()
+    start = np.array(data.qpos[qpos])
+    data.qfrc_applied[qvel[0]] = push * closing[0]
+    for _ in range(500):
+        tester.step()
+    travel = (np.array(data.qpos[qpos]) - start) * closing
+    tester.close()
+
+    assert travel[0] > 0.01
+    np.testing.assert_allclose(travel[1], travel[0], rtol=0.2)
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`$UPSTREAM`: `"moved": false`; checked 2026-12-26).
Not fixed upstream. Searched issues and pull requests for: mimic, finger equality, gripper finger independent, robotiq finger, rethink gripper finger, gripper coupled. None reports the untied fingers. Related:
- https://github.com/ARISE-Initiative/robosuite/pull/435 (open, last updated 2023-11-17) replaces both Robotiq models. Its new models contain the same joint equality between the two driven joints, with the same `solref` and `solimp`. If it is merged, the two Robotiq lines here are superseded; Panda and Rethink are not touched by it.
- https://github.com/ARISE-Initiative/robosuite/pull/878 (open) changes the Panda's inertias, not the tie. `fix.diff` applies on top of the case's copy of it (`git apply` in `runs/merge878`).
- https://github.com/ARISE-Initiative/robosuite/issues/478 and /issues/282 (open): loading problems of `robotiq_gripper_85.xml`, a different subject.

## tests
The whole suite does not fit this machine's memory in one process, so it ran in 41 parts, each through the shared tool and each on both versions:
`bash pjl/fixes/plate_push_swap-F01/scripts/suite_parts.sh pjl/fixes/runs/upstream pjl/plate_push_swap-F01 5ce6643f3092639d08f7b0f90ed1c6a84f50552c OUT.jsonl`; totals with `scripts/suite_table.py OUT.jsonl` (`evidence/suite.txt`). Each part is one call `python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/plate_push_swap-F01 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY --tests PATH --args="..."` with `MUJOCO_GL=osmesa`. The results are kept in `pjl/cache/suites/`.
- 322 tests with the fix: 260 passed, 61 skipped, 1 failed; every part reached its end on both versions. Before the fix: the same outcomes for the 318 tests that exist there.
- Changed: only the 4 new tests, absent -> passed.
- The one failure is the same on both versions: `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]` needs the optional package `mink`, which is not installed.
- New test `tests/test_grippers/test_coupled_fingers.py` (4 cases): run against the pinned version it fails in all 4.
- Not in the count: `test_action_playback.py` and `test_camera_transforms.py` cannot be imported here, on either version (the first needs `h5py`).
- `test_all_environments.py` and `test_env_determinism.py` are one test each that loops over all environments, too large for one process. `scripts/env_tests.sh` runs the unchanged test function for one environment per process (`evidence/env_tests.txt`): with the fix 17 of 19 environments pass the first and 7 of 19 the second. **The other 2 and 12 were not run for lack of memory: they were killed (exit 137), and so was the version without the fix.** No test failed.
- As a partial substitute, without images (`evidence/determinism.txt`): 6 environments run twice with the fix give identical hashes in each pair, among them TwoArmLift and TwoArmTransport, the two that were killed in the first test.
- Style: black 22.10.0 and isort 5.13.2 on `tests/test_grippers`: nothing to change.

## generality
**The class:** a hand in which one motor moves two opposed jaws, modelled with one actuator per jaw and no tie. Survey of all 17 entries of `GRIPPER_MAPPING` and their model files (`evidence/bench_base.json`; the case's `evidence/couplings.md`; `GRIPPER_MAPPING` in `robosuite/models/grippers/__init__.py`). The robot files hold no gripper joints of their own.

| hand (default on) | one motor for both jaws | tied before | with the fix |
|---|---|---|---|
| PandaGripper (Panda) | yes: patent WO2020193339A1; mimic joint in Franka's `franka_hand.xacro`; equality in Menagerie's `hand.xml` | no | tied, -1 |
| RethinkGripper (Sawyer, Baxter) | yes: `rethink_electric_gripper.xacro` of RethinkRobotics/baxter_common, r finger mimics l finger, multiplier -1 | no | tied, -1 |
| Robotiq85Gripper (UR5e, Kinova3, Tiago) | yes: ros-industrial `robotiq_arg2f_85_model_macro.xacro`, right outer knuckle mimics `finger_joint`, +1; equality in Menagerie's `2f85.xml` | no | tied, +1 |
| Robotiq140Gripper (IIWA) | yes: ros-industrial `robotiq_arg2f_140_model_macro.xacro`, same pair, -1 | no | tied, -1 |
| XArm7Gripper | yes | yes | unchanged |
| Jaco (2 classes), Robotiq 3-finger (2 classes) | no: separate finger motors | - | unchanged |
| BDGripper | one moving jaw | - | unchanged |
| Wiping, Suction, Null | no jaws | - | unchanged |
| Inspire and Fourier hands (4 classes; GR1) | not opposed jaws, see below | - | unchanged |

Sources are saved in `runs/sources/`. Only the driven outer knuckles of the Robotiq hands are tied, so their inner links can still adapt to an object.

**Push test on every hand** (`scripts/bench.sh`, `evidence/bench.md`): hand commanded open, 25 N (3 N m for hinged jaws) on one jaw only, closing, 1 s. Travel of the pushed / other jaw:

| hand | before | with the fix |
|---|---|---|
| Panda | 39.75 / -0.26 mm | 11.41 / 11.38 mm |
| Rethink | 23.59 / 0.24 mm | 12.26 / 12.23 mm |
| Robotiq 2F-85 | 70.4 / -0.1 mrad | 35.0 / 31.5 mrad |
| Robotiq 2F-140 | 108.8 / 0.0 mrad | 55.2 / 53.5 mrad |
| XArm7 (tied already) | 7.20 / 6.42 mrad | 7.20 / 6.42 mrad |

**Left out, with a reason: the Inspire and Fourier hands.** In them two or three joints *within* one finger are driven by copies of one command. The authors left the equality out on purpose and say so in the code (`inspire_hands.py:22`, `fourier_hands.py:22`: "the more correct way is to add <equality> tag in the xml however the tag makes finger movement laggy"). Measured on the index finger (`scripts/dex.py`, `evidence/dex.json`; ratio taken from the control ranges, not from a source): a 1 N m push on the outer joint alone moves it 0.43 rad and the inner joint 0, so the same kind of defect is there. But a tie there also changes the unloaded motion: the time to 95 % of closing goes from 5.27 / 3.12 s to 1.61 / 1.65 s (Inspire left, inner / outer joint) and from 0.80 / 3.71 s to 1.56 / 1.61 s (Fourier left). For the four jaws of this fix it does not (see correctness). The dexterous hands need real joint ratios and new gains: a separate change.

**Environments** (`scripts/survey.sh`, `evidence/survey.md`; without | with the fix, one 7.5 s random episode per line named `random_`, a scripted cube grasp with the hand centred or 12 mm off, seeds 0-2, per line named `lift_`; mismatch in mm for Panda and Rethink, mrad for Robotiq):

| run | hand | runs | identical | largest jaw mismatch, mm or mrad | success | lifted, mm (median) | cube shift while closing, mm (median) | solver warnings | finite |
|---|---|---|---|---|---|---|---|---|---|
| lift_IIWA_0 | Robotiq140Gripper | 3 | 0 | 64.331 \| 1.363 | 3 \| 3 | 133.2 \| 132.9 | 0.7 \| 0.9 | 0 \| 0 | True \| True |
| lift_IIWA_0.012 | Robotiq140Gripper | 3 | 0 | 105.544 \| 2.32 | 3 \| 3 | 132.9 \| 133.2 | 2.6 \| 6.3 | 0 \| 0 | True \| True |
| lift_Kinova3_0 | Robotiq85Gripper | 3 | 0 | 2365.3 \| 71.676 | 0 \| 0 | -10.1 \| -10.1 | 0.0 \| 0.0 | 0 \| 0 | True \| True |
| lift_Kinova3_0.012 | Robotiq85Gripper | 3 | 0 | 2175.029 \| 87.854 | 0 \| 0 | -10.1 \| -10.1 | 1.2 \| 1.3 | 0 \| 0 | True \| True |
| lift_Panda_0 | PandaGripper | 3 | 0 | 0.583 \| 0.0 | 3 \| 3 | 139.1 \| 139.1 | 0.0 \| 0.0 | 0 \| 0 | True \| True |
| lift_Panda_0.012 | PandaGripper | 3 | 0 | 2.61 \| 0.008 | 3 \| 3 | 138.9 \| 138.6 | 10.7 \| 10.9 | 0 \| 0 | True \| True |
| lift_Sawyer_0 | RethinkGripper | 3 | 0 | 15.686 \| 0.013 | 3 \| 3 | 137.4 \| 133.7 | 16.6 \| 13.9 | 0 \| 0 | True \| True |
| lift_Sawyer_0.012 | RethinkGripper | 3 | 0 | 8.093 \| 0.003 | 3 \| 3 | 137.7 \| 138.2 | 6.7 \| 7.9 | 0 \| 0 | True \| True |
| lift_UR5e_0 | Robotiq85Gripper | 3 | 0 | 2027.367 \| 289.023 | 0 \| 0 | -10.1 \| -10.1 | 0.0 \| 0.0 | 0 \| 0 | True \| True |
| lift_UR5e_0.012 | Robotiq85Gripper | 3 | 0 | 2480.657 \| 23.388 | 0 \| 0 | -10.1 \| -10.1 | 3.8 \| 4.6 | 0 \| 0 | True \| True |
| random_Door_Panda | PandaGripper | 1 | 0 | 15.021 \| 0.163 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Baxter | RethinkGripper | 1 | 0 | 10.498 \| 0.028 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_IIWA | Robotiq140Gripper | 1 | 0 | 289.255 \| 9.334 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Jaco | JacoThreeFingerGripper | 1 | 1 | 0.0 \| 0.0 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Kinova3 | Robotiq85Gripper | 1 | 0 | 441.692 \| 9.363 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Panda | PandaGripper | 1 | 0 | 2.231 \| 0.005 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Sawyer | RethinkGripper | 1 | 0 | 3.072 \| 0.062 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_SpotWithArmFloating | BDGripper | 1 | 1 | 0.0 \| 0.0 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_Tiago | Robotiq85Gripper | 1 | 0 | 1744.72 \| 27.084 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_UR5e | Robotiq85Gripper | 1 | 0 | 223.759 \| 15.349 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Lift_XArm7 | XArm7Gripper | 1 | 1 | 0.0 \| 0.0 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_NutAssemblySquare_Panda | PandaGripper | 1 | 0 | 2.206 \| 0.003 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_PickPlaceCan_Panda | PandaGripper | 1 | 0 | 18.97 \| 0.081 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Stack_Panda | PandaGripper | 1 | 0 | 2.206 \| 0.003 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_ToolHang_Panda | PandaGripper | 1 | 0 | 5.611 \| 0.024 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_TwoArmLift_PandaSawyer | PandaGripper+RethinkGripper | 1 | 0 | 3.733 \| 0.008 | 0 \| 0 |  |  | 0 \| 0 | True \| True |
| random_Wipe_Panda | WipingGripper | 1 | 1 | 0.0 \| 0.0 | 0 \| 0 |  |  | 0 \| 0 | True \| True |

- Where the situation occurs (Panda, Rethink, 2F-85, 2F-140) the largest jaw mismatch is smaller with the fix on every line; for Panda and Rethink it stays below 0.17 mm, against up to 22.7 mm without (TwoArmTransport, `evidence/determinism.txt`).
- Where the hand is not one of the four (Jaco, Spot, XArm7, Wipe) all 4 trajectories are bit-identical.
- The scripted grasp works for Panda, Rethink and 2F-140, 18 of 18 runs in both versions. With the 2F-85 (UR5e, Kinova3) it fails in all 12 runs of **both** versions. Without the fix its jaws split by more than 2 rad, far outside their joint range of 0 to 0.8 rad. With it the largest mismatch is 0.29 rad in one UR5e case and below 0.09 rad in the others. So this model has another defect that the tie reduces but does not remove; its cause was not traced here (upstream PR 435 replaces the model). Upstream's own lifting test for this hand (`test_robotiq_85.py`) passes in both versions.
- An XArm7 grasp run was dropped: the simulation diverges, identically in both versions. GR1 environments were not run in this survey because their default controller needs `mink`; the suite covers GR1 with each gripper.

## cost
`bash pjl/fixes/plate_push_swap-F01/scripts/cost.sh pjl/fixes/plate_push_swap-F01 sim/robosuite pjl/fixes/runs/upstream pjl/fixes/plate_push_swap-F01/runs/cost` (it calls `pjl/cost.py`; run last, nothing else running):

pass: run time +0.2 % (98 % interval -3.9 to +2.9 %, limit 5 %) over 7 environments, 100 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 2.17 | 1.88 | -8.2 % | 896 | 916 |
| PickPlaceCan Panda | 10 | 1.27 | 1.28 | +0.6 % | 754 | 749 |
| Lift Sawyer (Rethink) | 25 | 1.13 | 1.12 | -0.3 % | 949 | 946 |
| Lift UR5e (2F-85) | 3 | 1.45 | 1.32 | -9.0 % | 734 | 736 |
| Lift IIWA (2F-140) | 3 | 1.23 | 1.23 | +0.2 % | 918 | 916 |
| TwoArmLift Baxter (2 Rethink) | 3 | 2.11 | 2.13 | +0.6 % | 1061 | 1022 |
| Lift XArm7 (not changed) | 3 | 1.12 | 1.11 | -2.7 % | 553 | 558 |

The situation occurs in all of them except XArm7. Nothing stayed `open`. The interval is wide because the machine is shared; the tool decided `pass`. Memory shows no consistent change (-39 to +20 MB, both signs). What is added is one scalar constraint row per hand, the smallest a tie can be.

## correctness
**Key measurement** (`scripts/key.sh`, seed 25; `evidence/fingers.json`):

| | as is | fix |
|---|---|---|
| largest finger gap in the push | 31.28 mm | 0.09 mm |
| share of the push with a gap over 5 mm | 90 % | 0 % |
| finger motor 1 at its 20 N limit | 76 % of the push | 0 % |
| result | failure | success |

**Physics.** Let each motor push its finger with F.
- Symmetric load (free motion, a centred grasp): the tie carries no force, so nothing changes. Measured: unloaded closing takes the same time (0.344 s Panda, 0.150 s Rethink, 1.058 s 2F-85, 0.040 s 2F-140 to 95 %, against 0.344, 0.150, 1.058 / 1.054, 0.038 / 0.042), and a held cube still gets 20 N per Panda finger.
- Push on one finger: both motors resist it, up to 2F. This is what a one-motor hand does: a motor that presses each jaw with F does work 2F per unit of common travel, so one jaw alone is held with 2F. Check: 25 N against two springs of 1000 N/m and 2 x 1 N friction predicts 11.5 mm; measured 11.4 mm (`evidence/bench.md`).
- So the force question left open by the case is settled without a new number: 2 x 20 N on one finger is what the existing 20 N grasp force implies. Whether 20 N is right for the Franka Hand (its manual gives 30-70 N) is a separate matter and is not changed.

**The scene, all 50 seeds** (`python3 pjl/flip.py --push fix=fix.diff --seeds 0-49`, then `scripts/scene_table.py`; `evidence/scene.md`): 36 successes as is, 45 with the fix. 11 failures become successes, 2 successes become failures (35, 45). The fix gives the same state hash as the case's demo correction on 50 of 50 seeds, so the case's and the Judge's comparison with harmless changes holds for it unchanged.

| metric, median (min to max) | as is | fix |
|---|---|---|
| goal_distance_mm | 39.1 (34.2 to 223.8) | 39.0 (33.9 to 190.7) |
| policy_steps | 249.5 (92.0 to 300.0) | 185.0 (88.0 to 300.0) |
| retries | 1.0 (0.0 to 5.0) | 1.0 (0.0 to 4.0) |
| plate_tilt_deg | 4.7 (0.0 to 13.5) | 2.9 (0.1 to 18.5) |
| moved_mm_akita_black_bowl_1 | 177.4 (5.8 to 241.9) | 179.1 (8.1 to 251.6) |
| moved_mm_cream_cheese_1 | 132.5 (0.0 to 178.6) | 138.1 (0.0 to 181.2) |
| moved_mm_wine_bottle_1 | 0.0 (0.0 to 98.2) | 0.0 (0.0 to 107.1) |
| plate_first_move_s | 2.0 (0.6 to 3.4) | 2.0 (0.6 to 3.4) |

**Side effects** (seed 25, `scripts/side.py`, `evidence/side.json`; as is | fix): solver warnings 0 | 0; largest kinetic energy 11.057 | 11.057 J; solver iterations median 4 | 4, maximum 18 | 18; fastest finger motion 189 | 51 mm/s. In that seed the cream-cheese box is moved 116 mm instead of 9 mm, because the plate now gets as far as the box; over all seeds the median is 138 against 133 mm. No warnings and no non-finite state in any survey run.

**Known limit.** The effect on success depends on the arm's inertia: with pull request 878 and a higher arm gain the case found all seeds succeed with or without the tie. The finger gap itself remains there (up to 41.8 mm) without the tie.

## interactions
No fix was approved before this one (`pjl/history.md (not included)` is empty), so there is none to check against. With the new current version (`$RUN --seed 25 --base pjl/fixes/plate_push_swap-F01/current.diff`): largest finger gap 0.09 mm, success, state hash `185e258feca1dee8`, the same as with `--base base.diff --diff fix.diff` (`scripts/key.sh`, `evidence/fingers.json`).

## video
`evidence/key.mp4` (as is | fixed; seed 25, camera `close`, 3.0-6.6 s, 2x slower, as in the case; 0.63 MB), made from the runs of `scripts/key.sh`:
```bash
$VIDEO pjl/fixes/plate_push_swap-F01/runs/s25/as_is pjl/fixes/plate_push_swap-F01/runs/s25/fixed --out pjl/fixes/plate_push_swap-F01/evidence/key.mp4 --cam close --t0 3.0 --t1 6.6 --slow 2 --labels "as is" "fixed"
```

## balance
Four model files get one element each; no Python code, option, flag or condition. General where the evidence is (every one-motor, two-jaw hand), and it stops where it is not (dexterous hands).
- The equality: needed, it is the fix.
- `solref="0.005 1"`: with MuJoCo's default (0.02) the 2F-85 jaws still split under the push, 62.7 / 7.0 mrad (`evidence/bench.md`, `bench_mujoco_defaults`).
- `solimp="0.95 0.99 0.001"`: with MuJoCo's default the 2F-85 splits 40.9 / 26.3 mrad instead of 35.0 / 31.5 (`bench_default_solimp`). Panda and Rethink would do without it (0.06 instead of 0.03 mm); they get the same values so that all four hands have one line, the one Menagerie uses.
- Kept simple on purpose: the two actuators and their force limits stay, so the control interface is unchanged.

## pr_text
Couple the two fingers of the Panda, Rethink and Robotiq 2F grippers

**What is wrong**

The Franka Hand, the Rethink electric gripper and the Robotiq 2F-85 and 2F-140 have one motor that moves both fingers. Their models here have one actuator per finger and nothing that ties the fingers together, so a push on one finger folds that finger alone while the other one stays open. The real hands cannot do this. The manufacturers' or ROS-Industrial URDFs describe the second finger as a `mimic` joint of the first, and `xarm7_gripper.xml` in this repository already ties its two finger drives.

It shows up whenever a finger is loaded from one side, for example when pushing an object with the open hand. In a LIBERO-style plate-pushing episode the two Panda fingers differ by up to 31 mm; with this change by less than 0.1 mm.

**What this changes**

- Adds one joint `<equality>` between the two driven joints in `panda_gripper.xml`, `rethink_gripper.xml`, `robotiq_gripper_85.xml` and `robotiq_gripper_140.xml`, with the `solref` / `solimp` that MuJoCo Menagerie uses for the Franka Hand and the 2F-85.
- Adds `tests/test_grippers/test_coupled_fingers.py`: open the gripper, push one finger, check that the other one follows. It fails for all four grippers without the change.

Travel of the pushed / the other finger, open hand, push on one finger only (25 N, or 3 Nm for the Robotiq hands):

| gripper | before | after |
|---|---|---|
| Panda | 39.75 / -0.26 mm | 11.41 / 11.38 mm |
| Rethink | 23.59 / 0.24 mm | 12.26 / 12.23 mm |
| Robotiq 2F-85 | 70.4 / -0.1 mrad | 35.0 / 31.5 mrad |
| Robotiq 2F-140 | 108.8 / 0.0 mrad | 55.2 / 53.5 mrad |

**What stays the same**

Actuators, action and observation dimensions, joint names and force limits. Opening and closing without contact takes the same time. The two finger motors now act on one mechanism, so a push on a single finger is resisted by both (up to 2 x 20 N for the Panda).

**Please note**

- Trajectories with contact change for these grippers, so replaying recorded actions open loop can give a different result than before.
- Run time is unchanged within noise: +0.2 % (98 % interval -3.9 to +2.9 %) over seven environments.
- #435 replaces both Robotiq models and includes the same coupling; if it is merged first, the two Robotiq changes here can be dropped.
- The Inspire and Fourier hands copy one command to several joints of a finger instead of coupling them, as their code comments say. They are not changed here.

**Tests**

The existing tests give the same results before and after. On my machine `test_all_environments` and `test_env_determinism` had to be run one environment at a time, and some environments did not fit in memory (with or without this change); `test_action_playback` and `test_camera_transforms` could not be imported there. Please let CI run these.

