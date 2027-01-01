# Fix coffee_setup_mug-F02

## case
coffee_setup_mug-R02, both kept parts in one fix:
- P1 | the force limit of each finger motor is 20 N, below the lowest force of the real hand
- P2 | the motor is a weak spring towards "closed", so the squeeze depends on the object's width

BASE yes: `demo.diff` is the starting point. The change of the model file is the same, value for value; the fix adds a test, and the survey, side effects, merges and cost below.

Small corrections to the page (`minor:` lines of `ruling.md`), made in `explanation.html` and looked at with `render.py`:
- captions of Figures 1, 3 and 7: "level" became "nearly upright"; Figure 3 adds "it turns only 4° in the hand"
- equation (7): k′ and L′ are now italic, as elsewhere
- Table 1: the 30 N minimum quoted from [S2] is taken from the manual [S1]; only the two measured values are the paper's own

## level
Cause: two numbers of the hand's model, `kp` and `forcerange` of the finger motors in `panda_gripper.xml`. The squeeze is min(kp x q, limit), with q the opening of one finger: 1 N per mm, cut at 20 N.
- engine | change MuJoCo's position actuator | not chosen: no engine bug. The actuator does what the documentation says (XMLreference 3.3.1: gain kp, bias -kp; `forcerange` is the "range for clamping the force output")
- simulator core | a grasp force as a new option of the gripper or its controller (as the real `grasp` command has) | feasible, not chosen: it would be a new setting that somebody must set, and the default would still be wrong. Nothing measured here needs more than one value
- model defaults | the two numbers in the hand's own file | chosen: the cause lives there, and every environment and robot with this hand loads this one file
- special case | another force for the mug, for thin objects, or in RoboCasa only | not chosen: the real hand's force does not depend on the object

Parameter rule: the change takes effect by itself. No global default changes: `panda_gripper.xml` describes one device, and only `PandaGripperBase` loads it. For that device the old value is wrong at every width (`## generality`).

## patch
Branch `pjl/coffee_setup_mug-F02` in `pjl/fixes/runs/upstream`, commit 365d68d05b15b32b85e7c4af477e626cd6d6176a, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, which is still the upstream head. The commit carries the git identity of this machine and no tool credit line.
```diff
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb946348..67919722 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -7,8 +7,8 @@
         <mesh name="finger_vis2" file="meshes/panda_gripper/finger_longer.stl" />
     </asset>
     <actuator>
-        <position ctrllimited="true" ctrlrange="0.0 0.04" joint="finger_joint1" kp="1000" name="gripper_finger_joint1" forcelimited="true" forcerange="-20 20"/>
-        <position ctrllimited="true" ctrlrange="-0.04 0.0" joint="finger_joint2" kp="1000" name="gripper_finger_joint2" forcelimited="true" forcerange="-20 20"/>
+        <position ctrllimited="true" ctrlrange="0.0 0.04" joint="finger_joint1" kp="10000" name="gripper_finger_joint1" forcelimited="true" forcerange="-30 30"/>
+        <position ctrllimited="true" ctrlrange="-0.04 0.0" joint="finger_joint2" kp="10000" name="gripper_finger_joint2" forcelimited="true" forcerange="-30 30"/>
     </actuator>
     <worldbody>
         <body name="right_gripper" pos="0 0 0" quat="0.707107 0 0 -0.707107">
@@ -27,7 +27,7 @@
             </body>
             <body name="leftfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
                 <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
-                <joint name="finger_joint1" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="0.0 0.04" damping="100" armature="1.0" frictionloss="1.0"/>
+                <joint name="finger_joint1" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="0.0 0.04" damping="410" armature="1.0" frictionloss="1.0"/>
                 <geom type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger1_visual" rgba="0.499 0.499 0.499 1" />
                 <geom type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger1_collision"/>
                 <body name="finger_joint1_tip" pos="0 0.0085 0.056">
@@ -37,7 +37,7 @@
             </body>
             <body name="rightfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
                 <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
-                <joint name="finger_joint2" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="-0.04 0.0" damping="100" armature="1.0" frictionloss="1.0"/>
+                <joint name="finger_joint2" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="-0.04 0.0" damping="410" armature="1.0" frictionloss="1.0"/>
                 <geom quat="0 0 0 1" type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger2_visual" rgba="0.499 0.499 0.499 1" />
                 <geom quat="0 0 0 1" type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger2_collision"/>
                 <body name="finger_joint2_tip" pos="0 -0.0085 0.056">
diff --git a/tests/test_grippers/test_panda_gripper.py b/tests/test_grippers/test_panda_gripper.py
index 7b785a71..fedd0cc9 100644
--- a/tests/test_grippers/test_panda_gripper.py
+++ b/tests/test_grippers/test_panda_gripper.py
@@ -1,6 +1,8 @@
 """
 Tests panda gripper on grabbing task
 """
+import numpy as np
+import pytest
 
 from robosuite.models.grippers import GripperTester, PandaGripper
 
@@ -24,6 +26,35 @@ def panda_gripper_tester(render, total_iters=1, test_y=True):
     tester.close()
 
 
+@pytest.mark.parametrize("width", [0.01, 0.02, 0.06])
+def test_panda_gripper_force(width):
+    """
+    The real Franka Hand grasps with a set force of 30 to 70 N, whatever the width of the object.
+    """
+    tester = GripperTester(
+        gripper=PandaGripper(),
+        pos="0 0 0.3",
+        quat="0 0 1 0",
+        gripper_low_pos=-0.10,
+        gripper_high_pos=0.01,
+        box_size=[0.02, width / 2, 0.02],
+        render=False,
+    )
+    tester.start_simulation()
+    # open, lower, close and lift, then read the force of both fingers while the box is held in the air
+    for tester.gripper_z_is_low, tester.gripper_is_closed in [
+        (False, False),
+        (True, False),
+        (True, True),
+        (False, True),
+    ]:
+        for _ in range(500):
+            tester.step()
+    assert tester.object_height > 0.05
+    np.testing.assert_allclose(np.abs(tester.sim.data.actuator_force[tester.gripper_actuator_ids]), 30, rtol=0.05)
+    tester.close()
+
+
 if __name__ == "__main__":
     panda_gripper_tester(True, 20, True)
     panda_gripper_tester(True, 20, True)
```
`fix.diff` is this patch on the case's `base.diff` (F01's stand-in); `current.diff` is both together (`runs/mkdiff.sh`).

The values:
- limit 30 N: the lowest setting of the real hand (manual: 30-70 N, adjustable), and what a published control program sends for "close" (case, S1 and S3). It is the smallest change that puts the hand inside its real range.
- `kp` 10000 N/m: the limit then sets the squeeze when the fingers stay more than 6 mm apart, which for a rigid object means a grip wider than 6 mm. With 5000 N/m a 10 mm box gets 25 N (`evidence/hand.md`). A very light object is different: the pads sink into it, the fingers come closer, and the squeeze falls (`## generality`, RoboCasa objects). Open PR 893 uses the same value.
- finger damping 410 N s/m: only needed because the motor is stronger. The free fingers reach (30 - 1)/410 = 71 mm/s; before, 86 mm/s. The real hand's maximum is 50 mm/s: this fix comes closer but does not claim to correct the speed, which is the subject of PR 893.

## upstream_status
Upstream head at fix time: the pinned commit 5ce6643f. Searched issues and pull requests for "gripper force", "panda gripper", "forcerange", "grasp slip", "gripper kp": no issue about the grasp force of this hand. P2 is also corrected by open PR 893, P1 by none. The five open pull requests that change a file of this fix (`gh pr list`, `git merge-tree`); the merged trees were tested with `pytest tests/test_grippers`:
- open PR https://github.com/ARISE-Initiative/robosuite/pull/893 (start delay and speed of this hand) | `panda_gripper.xml`, `test_panda_gripper.py` | conflicts in both | keep `kp` 10000 and +-30 N, and both tests. With damping 410 its timing test fails (71 mm/s per finger, it allows 50), because the speed is (limit - 1 N)/damping. With damping 620: 11 passed; 46.8 mm/s
- open PR https://github.com/ARISE-Initiative/robosuite/pull/892 (couple the two fingers) | `panda_gripper.xml` | merges cleanly | its test fails for the Panda: it pushes one finger with 60 N, which the two motors (2 x 30 N) now just hold. With 90 N in that test: 14 passed. It should be merged together with this fix, because it removes the sideways creep (`## correctness`)
- open PR https://github.com/ARISE-Initiative/robosuite/pull/878 (Franka's inertias) | `panda_gripper.xml` | conflicts in the two finger blocks | keep its `inertial` lines and damping 410: 10 passed
- open PR https://github.com/ARISE-Initiative/robosuite/pull/888 (torsional friction) | `panda_gripper.xml` | merges cleanly | 41 passed (with its own `tests/test_models`)
- open PR https://github.com/ARISE-Initiative/robosuite/pull/855 (fingertip inertia) | `panda_gripper.xml` | merges cleanly | 10 passed

Sent from this workspace and not merged: coffee_setup_mug-F01, https://github.com/robocasa/robocasa/pull/257. It is in another repository and shares no file, but the two depend on each other for light, thin objects (`## interactions`). Still open at commit 1814ec5, the version measured here.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/coffee_setup_mug-F02 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY --split file --jobs 3` (with `MUJOCO_GL=cgl`): before 260 passed, 61 skipped, 1 failed; after 263 passed, 61 skipped, 1 failed. Changed: only the three cases of the new test (absent -> passed). The failure is the same on both sides: `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]`.
New test `test_panda_gripper_force`: closes the hand on boxes 10, 20 and 60 mm wide, lifts them, and reads the force of both finger motors: 30 N within 5 %. On the pinned commit the three cases fail with 5.2, 10.2 and 20 N.
Style: black 22.10.0 and isort 5.13.2 on the changed Python file: clean.

## generality
**Where it occurs.** `panda_gripper.xml` is loaded only by `PandaGripperBase` (search for the file name in robosuite and robocasa). `PandaGripper` is the default hand of the `Panda` and `PandaOmron` robots, so the weak squeeze occurs in every task with them, in robosuite and RoboCasa.

**Every width** (`evidence/hand.py`, the hand alone; `evidence/hand.md`), squeeze per side:

| width mm | 2 | 4 | 6 | 10 | 20 | 30 | 40 | 70 |
|---|---|---|---|---|---|---|---|---|
| as is, N | 1.5 | 2.5 | 3.4 | 5.4 | 10.3 | 15.2 | 20 | 20 |
| fix, N | 12.3 | 20.7 | 29.3 | 30 | 30 | 30 | 30 | 30 |

These are rigid boxes of 350 g. Below 6 mm the squeeze still falls with the width, though it is about 8 times the present one.

**RoboCasa objects** (`evidence/hold_objects.sh`, `hold_objects.py`, adapted from the Reviewer's test; every run in `evidence/hold_objects.md`). The arm rises, the object is put between the pads, the hand closes, holds 1 s still and is shaken 2 s. 26 categories: 14 with thin handles or blades (4 draws each), 12 others (2 draws each), so 80 pairs at the library's masses and 80 with F01's densities (the real branch of pull request 257, not the stand-in). Medians of all 16 draws of fork, knife, spoon and spatula:

| cutlery | squeeze N, as is -> fix | deepest contact mm | largest deepest contact mm | slip after shaking mm | still held |
|---|---|---|---|---|---|
| library masses (1 to 9 g) | 4.0 -> 10.6 | 1.1 -> 3.9 | 3.7 -> 7.8 | 0.8 -> 3.3 | 16 -> 15 of 16 |
| F01's densities (38 to 198 g) | 5.1 -> 29.0 | 0.19 -> 0.57 | 0.57 -> 1.54 | 1.9 -> 0.5 | 16 -> 16 of 16 |

- At the library's masses the fix makes thin light objects worse in part: the pads sink in more than 3 mm in 33 of 75 draws held by both (as is 7), touch each other through the object in 11 (as is 0), and the squeeze of two falls (spatula 2.6 -> 2.1 N, ladle 6.8 -> 4.7 N). One object that was held is lost: `fork_1`, 1.8 g, when shaken.
- With F01's densities nothing that was held is lost, and one ladle that slipped out as is now stays. 67 of the 76 draws held by both get 27 N or more. Contacts deeper than 3 mm: 2 as is, 6 with the fix, which are the paper cup (11 g, both draws, also as is), one wooden spoon of 14 g and three straws.
- So the cause is the mass of the objects, not the hand: only the density differs between the two rows. MuJoCo defines a soft contact by acceleration, so the same force presses deeper into a lighter object.
- What stays with F01: a drinking straw (about 1 g, its real mass) is still pressed 2.1 to 6.3 mm deep (squeeze 0.6 to 26 N), and that wooden spoon gets 0.9 N (as is 2.5 N). Both are still held.
- RoboCasa does have objects that end up less than 6 mm between the fingers: 10 of 76 draws with F01's densities. Of these, one fork and two spoons (4.2 to 5.0 mm) get 21 to 25 N instead of 30.

```bash
F=pjl/fixes/coffee_setup_mug-F02; O=<output directory>
bash pjl/fixes/coffee_setup_mug-F01/evidence/tree.sh pjl/coffee_setup_mug-F01 $F/runs/trees/robocasa_f01   # F01's branch, once
bash $F/evidence/hold_objects.sh $O/hold $F/runs/trees 4 && $PY $F/evidence/hold_table.py $O/hold $O/hold_objects.md
for t in asis fix m892; do bash $F/evidence/py.sh $F/runs/trees/$t $F/evidence/creep.py $F/evidence/hand.py $O/creep_$t.json; done
bash $F/evidence/creep_scene.sh $O/log $F/evidence/fix_and_892.diff && $PY $F/evidence/creep_scene.py $O/creep_scene.md $O/log/{asis,fix,m892}_??
```

**Is `kp` 30000 better?** With F01's densities it gives those three 30 N, but it presses the straws and the light wooden spoon further in (pads touch in 4 of 56 draws instead of 2), and nothing more is held. I kept 10000, which is also the value of PR 893.

**Other tasks** (`evidence/survey.sh`, `grasp_env.py`; `evidence/survey.md`): a script grasps, lifts and holds an object for 2 s in eight robosuite tasks, three seeds each (Lift, Stack, PickPlace Can / Milk / Bread / Cereal, NutAssembly Square / Round). Squeeze 14-20 N before, 29-30 N after, in all 24. All 24 are lifted, held and released before and after. Door, ToolHang, TwoArmLift and TwoArmHandover ran with random actions: states finite, no solver warning.

**Where it does not occur.** Nothing changes: bit-identical states over the whole episode for Lift with Sawyer, UR5e, IIWA, Jaco and Kinova3, NutAssemblySquare with Sawyer, Door with UR5e, TwoArmLift with Baxter, and Wipe with a Panda (it has another tool). Lift with xArm7 is not in the list: my script stops on both versions, because `XArm7Gripper._important_geoms` names geoms that its model does not have (a separate, existing defect). Its file is not touched.

**Other grippers with a position spring.** Their squeeze also depends on the width, but they are other devices with other force ranges, and this fix does not claim anything about them:
- Rethink: same `kp` and limit; 12 N at 20 mm, 20 N from 40 mm. The maker's driver sets the holding force in percent of the maximum, 30 % by default (baxter_interface, `gripper.py`). I found no source for the maximum in newtons, so I cannot say that 12-20 N is wrong.
- Robotiq 2F-140: 3 N at 20 mm, 12 N at 30 mm, 29 N at 70 mm. Robotiq's product sheet gives 10-125 N (read in a search result only). From 30 mm it lies inside.
- Robotiq 2F-85: 16-21 N on the cube of Lift (Kinova3, UR5e); product sheet 20-235 N (same). Alone, without an arm, this model was not stable in my test, so I have no curve over the width.

## cost
`bash pjl/fixes/coffee_setup_mug-F02/runs/cost.sh` (`pjl/cost.py` with the scene and eight robosuite tasks; run alone, after the fix was final):

pass: run time -0.6 % (98 % interval -1.5 to +0.2 %, limit 5 %) over 9 environments, 54 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 6.72 | 6.74 | +0.3 % | 2095 | 2092 |
| Lift-Panda | 3 | 0.60 | 0.59 | -0.5 % | 830 | 826 |
| PickPlaceCan-Panda | 3 | 0.77 | 0.76 | -0.8 % | 818 | 818 |
| NutAssemblySquare-Panda | 3 | 0.77 | 0.75 | -4.1 % | 814 | 860 |
| NutAssemblyRound-Panda | 3 | 0.77 | 0.76 | -1.4 % | 817 | 824 |
| TwoArmLift-Panda | 3 | 1.17 | 1.15 | -1.7 % | 1157 | 1181 |
| Door-Panda | 3 | 0.58 | 0.58 | +0.2 % | 828 | 826 |
| Lift-UR5e | 3 | 0.69 | 0.69 | +0.1 % | 800 | 802 |
| Lift-Sawyer | 3 | 0.61 | 0.61 | +0.1 % | 1056 | 1079 |

`open`: none. The hand is in the first seven rows; the last two (UR5e, Sawyer) do not have it and give identical states. The fix adds no computation.
Peak memory: the differences are noise. The largest in the table (NutAssemblySquare, 814 and 860 MB) was repeated with one seed, 12 runs per side in alternating order (`evidence/memory.sh`, `memory.txt`): median 818 MB without and 823.5 MB with the fix, while equal runs of one side spread from 813 to 985 MB.

## correctness
**Key measurement** (seed 6, mug 0.353 kg; `measure_grip.py` of the case, `evidence/key.json`):

| | squeeze (motor 1, median) | largest turn in the hand | closing speed | mug to its place | success |
|---|---|---|---|---|---|
| as is | 5.8 N | 57.9 deg | 82 mm/s | 164 mm | no |
| fix | 28.5 N | 4.0 deg | 71 mm/s | 15.6 mm | yes |

The state hash with `fix.diff` is the same as with `demo.diff` (bb906115845d341f...), so the case's and the Judge's measurements hold for the fix.

**Flip tests with the fix** (`runs/flips.sh`; only the runs of the fix, and some of the Judge's, are new, the others are kept results). Every row is the same as in the case's table and the Judge's table.
- the case's 30 episodes: 13 of 30 results change (2 success to failure, 11 failure to success); a harmless change flips 6 of 60: flips. Successes 12 -> 21 (`evidence/flips_case.md`)
- the Judge's 90: 29 of 90 results change (5 success to failure, 24 failure to success); a harmless change flips 25 of 180: flips. Successes 35 -> 54 (`evidence/flips_judge.md`)

Other quantities of the scene, medians as is -> fix: slip of the mug in the hand 49.5 -> 15.4 mm and 47.1 -> 20.3 mm, distance from the place 103 -> 25.9 mm and 80.9 -> 32.3 mm, height of the lift 74.4 -> 77.1 mm and 72.9 -> 73.1 mm (30 and 90 episodes).

**Physics.** At the limit the squeeze is 30 N whatever the width, as equation (7) of `explanation.html` says and as the real hand holds a set force. With q = 2.85 mm on finger 1 in seed 6 the spring gives 28.5 N: the handle sits off-centre.

**Every transition of the hand** (`evidence/hand.md`). The fix adds no delay, ramp or rate limit; the command path is not touched.
- closing and opening in free motion: 86 -> 71 mm/s at most; 90 % of the travel takes 0.546 -> 0.518 s (closing) and 0.546 -> 0.524 s (opening)
- opening from a held object: the fingers start at the same time or up to 50 ms earlier (10 mm: 0.090 -> 0.056 s; 40 mm: 0.262 -> 0.252 s), because the stiffer motor follows the command more closely
- first contact: the force rises to at most 32.6 N, 9 % above the limit, for a moment

**After a reset or a saved model** (`evidence/saved_model.py`, `saved_model.txt`). Fresh, after a reset, and from the saved XML: the new drive. A model XML recorded before the change keeps the old drive, so playing back such a demonstration with its own model gives the old hand.

**Side effects.**
- Deeper soft contacts. Contact depth grows with the force: 0.78 -> 1.07 mm (Lift), 1.3 -> 2.3 mm (square nut), 1.8 -> 2.8 mm (bread). The soft contacts are in the objects' files and were there before. On RoboCasa's cutlery at its library masses of a few grams the effect is large: median 1.1 -> 3.9 mm, at most 7.8 mm, more slip, and one 1.8 g fork lost. With F01's densities it is 0.19 -> 0.57 mm and nothing is lost (`## generality`).
- Sideways creep: for objects up to 40 mm wide this is a larger unreal motion than before. The two simulated fingers are not coupled. When both motors are at their limit, nothing centres the object, and a steady load along the closing direction moves it until one finger is almost closed or the other is fully open. As is, the spring stops a box of up to 40 mm after a few millimetres. Movement after 2 / 10 s (`evidence/creep.py`, the Reviewer's test with more widths; `evidence/creep.md`):

| box, load | as is | fix | fix + PR 892 |
|---|---|---|---|
| 10 mm, 3.5 N | 1.6 / 1.8 mm | 2.3 / 2.3 mm | 0.03 / 0.03 mm |
| 20 mm, 1 N | 0.4 / 0.5 mm | 0.7 / 3.4 mm | 0.01 / 0.01 mm |
| 20 mm, 3.5 N | 1.6 / 1.8 mm | 3.7 / 7.3 mm | 0.03 / 0.03 mm |
| 30 mm, 3.5 N | 1.6 / 1.8 mm | 3.7 / 12.3 mm | 0.03 / 0.03 mm |
| 40 mm, 3.5 N | 2.5 / 3.6 mm | 3.7 / 17.3 mm | 0.03 / 0.03 mm |
| 50 mm, 3.5 N | 7.2 / 8.6 mm | 3.7 / 15.3 mm | 0.03 / 0.03 mm |
| 60 mm, 3.5 N | 10.1 / 10.1 mm | 3.7 / 10.3 mm | 0.03 / 0.03 mm |

  In the scene itself (six logged episodes, held 2 to 6 s; `evidence/creep_scene.sh`, `creep_scene.py`, `creep_scene.md`) the pair of fingers moves sideways by at most 0.5 to 13.5 mm as is, 0.4 to 11.1 mm with the fix, and 0.03 mm with the fix and PR 892.
  The real hand's one motor drives both fingers, so it does not creep. PR 892 couples them, and **it should be merged together with this fix**. The fix does not need it to correct the results: the flip tests above are without it. With both, 16 of 30 results change (3 success to failure, 13 failure to success; harmless 6 of 60; successes 12 -> 22) and 33 of 90 (4 and 29; harmless 25 of 180; successes 35 -> 60) (`evidence/flips_892_case.md`, `flips_892_judge.md`). I did not add the coupling here: it is a separate cause, it also concerns other grippers, and it has its own pull request.
- Round nut. In NutAssemblyRound the handle can slip off the flared end next to the ring when the script grasps it there; the nut then jumps up to 13 mm in the hand and is held again. This happens before and after: more than 3 mm in 5 of 15 seeds as is and in 4 of 15 with the fix (`survey.md`, `survey_nuts.md`).
- Over the 30 grasps with a square or round nut, one that failed as is (square, seed 3) is lifted with the fix, and none is lost.
- No solver warning in any survey run.

**What stays open.** The sources do not say in words whether 30 N is the force per finger or the sum of both. A gauge at the fingertip reads 31 N at a 32 N command, which fits per finger.

## interactions
Approved before: coffee_setup_mug-F01 (mass of RoboCasa's objects). It shares no code with this fix; its stand-in is in `robosuite/models/objects/objects.py`.
- this case, `$RUN --seed 6 --base pjl/fixes/coffee_setup_mug-F02/current.diff`: the same state hash as with `--diff fix.diff`; 28.5 N, 4.0 deg, success
- F01's case, `$RUN --seed 21 --base pjl/fixes/coffee_setup_mug-F02/current.diff` and `measure_mug.py` of R01 (`evidence/key_R01.json`): the mug weighs 338.6 g (22.6 g without F01) and its load on the grasp is 0.181 N m (0.013 N m), so F01's correction shows. With F01 alone this mug turned 72.0 deg in the hand and the episode failed; with both it turns 6.0 deg and succeeds, as expected from a hand with the real force

- the two fixes depend on each other. F01 without this fix: real masses that the weak hand no longer holds (F01's own flip tests, mostly success to failure). This fix without F01: the 30 N press the pads several millimetres into objects of a few grams (`## generality`). Together: 21 to 30 N on cutlery, contacts up to 1.5 mm, nothing lost. Neither needs the other to run, and the order of merging does not matter for the code; RoboCasa users should take both

## video
`evidence/key.mp4` (1.5 MB, 9 s, H.264): seed 6, as is | with the fix; camera, seed and time window of the case's clip. `evidence/key_poster.png`: its frame at 5.6 s of the run.
```bash
$RUN --seed 6 --out $F/runs/as_is --base $CASE/base.diff
$RUN --seed 6 --out $F/runs/fixed --base $CASE/base.diff --diff $F/fix.diff
$VIDEO $F/runs/as_is $F/runs/fixed --out $F/evidence/key.mp4 --cam close --t0 4.4 --t1 7.4 --slow 3 --labels "as is" "with the fix"
```

## balance
Three numbers per finger in one file. No new option, flag, condition or code path.
- `forcerange`: needed, P1. The limit alone changes nothing on a thin object (Judge: 0 of 10), because the weak spring never reaches it.
- `kp`: needed, P2. Alone it leaves the hand at 20 N, below the real range.
- damping: needed with the two others. With the old 100 N s/m the stronger motor moves the free fingers at 193 mm/s (before the fix 86, with 410 N s/m 71), and a side load of 3.5 N moves a held 20 mm box 7.3 mm in 2 s instead of 3.7 mm (`evidence/hand.md`).

Given up for simplicity: a force that the user can set (the real hand has 30-70 N), full force when the fingers end less than 6 mm apart (some forks and spoons: 21 to 25 N), and the coupling of the fingers, which PR 892 brings and which should be merged with this fix.

## pr_text
Give the Panda gripper the grasp force of the real Franka Hand

The simulated Franka Hand squeezes thin objects with a few newtons and never with more than 20 N. The real hand grasps with a set force of 30 to 70 N, whatever the width of the object. So objects slip or swing in simulation that the real hand would hold.

Each finger motor is a position spring (`kp` 1000 N/m) cut at 20 N, so the squeeze is 1 N per mm of finger opening:

| width of a rigid box | 2 mm | 6 mm | 10 mm | 20 mm | 30 mm | 40 mm and more |
|---|---|---|---|---|---|---|
| before, N per finger | 1.5 | 3.4 | 5.4 | 10.3 | 15.2 | 20 |
| after, N per finger | 12.3 | 29.3 | 30 | 30 | 30 | 30 |

Franka's [manual](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf) gives "Grasping (continuous) force adjustable [N] 30-70". A force gauge at the fingertip [measured](https://arxiv.org/abs/2602.10013) 31 N at a command of 32 N. I took the low end, 30 N, which is also what [deoxys](https://github.com/UT-Austin-RPL/deoxys_control/blob/main/deoxys/deoxys/franka_interface/franka_interface.py) sends to close the hand. The manual does not say whether the value is per finger or for both; the gauge fits per finger.

**Changes** (`panda_gripper.xml`)
- force limit of each finger 20 -> 30 N
- `kp` 1000 -> 10000, so that the limit sets the squeeze whenever the fingers stay more than 6 mm apart
- finger damping 100 -> 410, so that the stronger motor does not move the fingers faster (at most 71 mm/s, before 86; the real hand: 50)
- new test `test_panda_gripper_force`: 30 N on boxes of 10, 20 and 60 mm

**Effect on results**
I replayed human demonstrations of RoboCasa's `CoffeeSetupMug` (pick a mug by its handle, put it under the coffee machine) with a tracking controller, with the mug at a realistic weight. In the example I looked at closely, the hand held the handle with 5.8 N and the mug swung 58 degrees; with this change it is 28.5 N and 4 degrees. "Harmless change" is `kp` 5 % up or down, to show how easily results flip by themselves.

| episodes | results that change | success to failure | failure to success | harmless change |
|---|---|---|---|---|
| first test | 13 of 30 | 2 | 11 | 6 of 60 |
| second test, other episodes | 29 of 90 | 5 | 24 | 25 of 180 |
| - its first 30 | 8 of 30 | 2 | 6 | 8 of 60 |
| - its other 60 | 21 of 60 | 3 | 18 | 17 of 120 |

The two tests differ: the effect is smaller in the second one, and its first 30 episodes alone did not separate it from a harmless change; the 90 together do. With #893 applied, raising only the limit from 20 to 30 N changes 13 of 30 (0 success to failure, 13 failure to success; harmless 7 of 60) and 12 of 30 (1 and 11; harmless 8 of 60). With #892 applied together with this change, 16 of the 30 change (3 and 13; harmless 6 of 60) and 33 of the 90 (4 and 29; harmless 25 of 180). At 70 N instead of 30 N, 15 of the first 30 change (2 and 13; harmless 6 of 60).

**What changes for users**
- Everything that uses the Panda gripper holds objects more firmly. Policies trained with the weak grip may behave differently.
- A demonstration played back with its own recorded model XML keeps the old hand, because the drive is in that XML.
- Soft contacts are pressed deeper, for example 0.8 -> 1.1 mm for the cube in `Lift` and 1.3 -> 2.3 mm for the square nut.
- **RoboCasa's thin, light objects need robocasa/robocasa#257 as well.** Its forks, knives, spoons and spatulas weigh only a few grams today, and 30 N press the pads deep into them. I held 16 draws of these four categories and shook them (medians, before -> after this change):

  | | squeeze | deepest contact | slip | still held |
  |---|---|---|---|---|
  | today's masses | 4.0 -> 10.6 N | 1.1 -> 3.9 mm (at most 7.8) | 0.8 -> 3.3 mm | 16 -> 15 |
  | realistic masses (robocasa/robocasa#257) | 5.1 -> 29.0 N | 0.2 -> 0.6 mm (at most 1.5) | 1.9 -> 0.5 mm | 16 -> 16 |

  At today's masses the pads even touch each other through some objects, the squeeze of two (a spatula, a ladle) falls, and one 1.8 g fork is shaken out. Over 26 categories with robocasa/robocasa#257 nothing that was held is lost. Drinking straws (1 g) and one 14 g wooden spoon are still pressed 2 to 6 mm deep.
- **Please merge #892 together with this.** The two fingers are not coupled, so a steady load along the closing direction slowly pushes a held object sideways. Before, the weak spring stopped this after a few millimetres for objects up to 40 mm wide; at the force limit it goes on until a finger reaches the end of its travel. With 3.5 N for 10 s: 1.8 -> 7.3 mm on a 20 mm box, 3.6 -> 17.3 mm on a 40 mm box (after 2 s: 1.6 -> 3.7 and 2.5 -> 3.7 mm). #892 couples the fingers, as in the real hand, and brings this to 0.03 mm.
- When the fingers end less than 6 mm apart, the squeeze is still below 30 N: 12 N on a rigid 2 mm box, 21 to 25 N on some forks and spoons with realistic masses.
- All other grippers are unchanged: 9 robot and task combinations without this hand give bit-identical states.
- Run time: -0.6 % over 9 environments (98 % interval -1.5 to +0.2 %). Memory: unchanged within the noise.

**Tests**
The test suite gives the same results before and after, plus the three new cases (one GR1 controller test fails on both). `black` and `isort` are clean.

**Other pull requests**
- #893 (start delay and speed of this hand) changes the same lines and conflicts. It also sets `kp` to 10000 but keeps 20 N. The one merged second should keep +-30 N and set the finger damping to 620, because the closing speed is (limit - 1 N) / damping. Both tests pass then, and the fingers close at 47 mm/s.
- #892 (coupled fingers) should go in together with this one, see above. It merges cleanly, but its test pushes one Panda finger with 60 N, which two motors of 30 N just hold. The one merged second should raise that push, for example to 90 N; it passes then.
- #878 (inertias) conflicts in the lines next to the finger joints: keep its `inertial` lines and this damping.
- #855 and #888 merge cleanly, and the gripper tests pass with each.
- robocasa/robocasa#257 (realistic object masses) is in the other repository and has no conflict. Each works without the other, but RoboCasa needs both: heavier objects need this grip, and this grip needs objects that are not a few grams.

## review_answers
1 | Repeated on 26 RoboCasa categories (80 pairs at the library's masses, 80 with F01's real branch). Your picture holds, and one object is lost at the library's masses (a 1.8 g fork). With F01's densities cutlery gets 21 to 30 N, contacts stay at or below 1.5 mm, and nothing held is lost. Dependence of the two fixes stated, pull request 257 named in the PR text. Values of the fix unchanged: kp 30000 holds nothing more. `fix.diff`, `current.diff` and the branch are the same as in the first review, so tests, cost, key measurement and video stand | `evidence/hold_objects.md` (`hold_objects.sh`, `hold_objects.py`, `hold_table.py`, `py2.sh`); `## generality`, `## correctness`, `## interactions`, `## pr_text`
2 | Statements corrected: the 6 mm are the distance of the fingers, equal to the width only for rigid objects; the sentence that no task measured here has thinner objects is removed; the forks and spoons below 6 mm are given with their squeeze | `## patch`, `## generality`, `## balance`, `## pr_text`; `evidence/hold_objects.md`
3 | 10 s creep reported for six widths, and called a larger unreal motion up to 40 mm. The text now says that pull request 892 should be merged together with this fix, and gives the creep and the flip tests with both | `evidence/creep.md`, `evidence/creep_scene.md`, `evidence/flips_892_case.md`, `evidence/flips_892_judge.md`; `## correctness`, `## upstream_status`, `## pr_text`
