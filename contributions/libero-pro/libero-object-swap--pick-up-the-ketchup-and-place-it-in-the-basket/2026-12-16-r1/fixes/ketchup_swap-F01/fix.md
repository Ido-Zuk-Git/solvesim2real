# Fix ketchup_swap-F01

## case
ketchup_swap-R01 (robosuite 1.5.2 at 5ce6643f, MuJoCo 3.9.0). Kept parts:
- P1 | every Panda joint gets the generic default armature 5/(i+1) = 5.0…0.71 kg·m² (robot.xml sets none; robot_model.py:78-80); Franka's reflected rotor inertia is 0.61…0.21 kg·m².
- P3 | arm link inertials are round-number placeholders (link1 3 kg with I 0.3 kg·m², link7 0.5 kg with 0.05).
- P4 | hand, flange, finger and fingertip-pad inertials are placeholders (pad 0.01 kg with 0.01 kg·m²: radius of gyration 1 m in a 26 mm body; hand COM 0.17 m out).
- P5 | MuJoCo's fluid model turns P3/P4 into 0.8–2.45 m drag boxes (1.60 N·m drag at joint 6); corrected through P3/P4, the air model itself (base.xml) unchanged.

Human decision: `BASE yes`. The fix keeps the demo's design (same two model files; per-joint armature = Franka motor inertia × gear ratio², the demo's values unchanged; placeholder inertials replaced by Franka data; flange and pad bodies made nearly massless) and makes it general and correct:
- Inertial source: the demo used franka_ros `inertial.yaml`, whose header says it "does not contain official inertial properties" (Gaz et al. identification). Its link1 tensor is physically impossible (radius of gyration 0.377 m > the link's 0.215 m extent, a 1.30 m drag box; `evidence/survey/models_*`, run on the demo values: link1 k/r 1.75, link7 1.09) because a fixed-base identification cannot observe it. The fix uses Franka's official description (`frankarobotics/franka_description`, `robots/fer/inertials.yaml`, `end_effectors/franka_hand/inertials.yaml`), whose products of inertia are given with the opposite sign of the URDF/MJCF tensor convention (shown against each link's own mesh, `evidence/survey/sign_check.txt`); they are negated. With these values every Panda/PandaGripper body is physically possible (k/r ≤ 0.54) and every COM lies 3.8–28 mm from its mesh centroid (`## correctness`).
- link0 (same placeholder class, 4 kg with I 0.4) is included: welded on a fixed base, but it moves with the base of PandaOmron.
- Fingertip pad inertial centred on the pad box with a box-consistent tensor (as in open upstream PR #855, but 1 g: the pad's mass is part of Franka's 29 g finger).
- A regression test.

## level
Cause: the Panda model files (`robots/panda/robot.xml`, `grippers/panda_gripper.xml`) carry no armature and placeholder inertials, so `RobotModel.__init__` fills the generic armature default `5.0 / (i + 1)` (robot_model.py:78-80, `force=False`: any value in the model file takes precedence) and MuJoCo integrates the placeholder inertias; MuJoCo's fluid "inertia model" then sizes each body's drag box from its inertia [S6].
- engine | MuJoCo treats armature, inertials and the fluid inertia-box model exactly as documented (armature = rotor inertia × gear ratio², XMLreference joint/armature [S5]; equivalent inertia box, Computation/fluid [S6]; equation of motion [S11]). Intended, documented behaviour, not an engine bug; nothing to change in the engine (rule 8, corrector step 3). Not chosen.
- simulator core | (a) change the generic default `5.0 / (i + 1)` in robot_model.py: it also applies to Sawyer, IIWA, UR5e, Kinova3, Jaco, XArm7, GR1, Spot arm and Tiago (`evidence/survey/models_without.txt`, armature column), for which no manufacturer rotor data was gathered; changing it is a global default flip without evidence that it is wrong for each robot (parameter rule), and it would not touch the placeholder inertials (P3, P4, P5). (b) the air model of `base.xml` (density 1.2, viscosity 2e-5) is real air and correct; the drag comes from the inertias fed into it. The core already does the right thing: a robot's own model value overrides the generic default. Not chosen.
- model defaults (chosen) | the Panda's own model files carry the Panda's own data: armature from Franka's motor inertia and gear ratio, inertials from Franka's description. Applied automatically wherever the Panda arm or the Panda gripper model is loaded (Panda, PandaOmron, PandaDexRH, PandaDexLH, any arm given `PandaGripper`), and nowhere else: every other robot/gripper compiles and runs bit-identically (`## generality`).
- special case | a per-scene or per-environment override: not needed, the model level covers every use.

This is a parameter fix in the sense of the parameter rule: automatic (part of the model, no user setting), the global default untouched, applied exactly where the parameter belongs to (the Panda arm and gripper models; the condition is "this model is loaded", evaluated by the simulator when it builds the model), and bit-identical elsewhere.

## patch
Branch `pjl/ketchup_swap-F01` in `pjl/fixes/runs/upstream`, commit 7355a6bc295c73a687c94f6f15cf5e66ec9ade3a, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (upstream head at fix time, unchanged). `fix.diff` = `current.diff` = this commit's diff (the case's base.diff is empty).
```diff
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -13,7 +13,10 @@
         <body name="right_gripper" pos="0 0 0" quat="0.707107 0 0 -0.707107">
             <site name="ft_frame" pos="0 0 0" size="0.01 0.01 0.01" rgba="1 0 0 1" type="sphere" group="1"/>
-            <inertial pos="0 0 0.17" quat="0.707107 0.707107 0 0" mass="0.3" diaginertia="0.09 0.07 0.05" />
+            <!-- Inertials: Franka's description (franka_description end_effectors/franka_hand/inertials.yaml), rotated into
+                 this frame and products of inertia negated into MJCF's tensor convention. The fingertip bodies only
+                 hold the pad collision boxes; the pads' mass is part of the finger. -->
+            <inertial pos="-0.0119128 -3.76e-05 0.020726" mass="0.6544" fullinertia="0.0003 0.00186 0.00174 0 -2e-05 0" />
@@ -26,22 +29,22 @@
             <body name="leftfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
-                <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
+                <inertial pos="0 0.015285 0.0219675" mass="0.0291" fullinertia="8.49e-06 8.53e-06 1.77e-06 0 0 1.06e-06" />
                 <body name="finger_joint1_tip" pos="0 0.0085 0.056">
-                    <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
+                    <inertial pos="0 -0.005 -0.015" mass="0.001" diaginertia="2.67e-8 4.27e-8 2.67e-8" />
             <body name="rightfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
-                <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
+                <inertial pos="0 -0.015285 0.0219675" mass="0.0291" fullinertia="8.49e-06 8.53e-06 1.77e-06 0 0 -1.06e-06" />
                 <body name="finger_joint2_tip" pos="0 -0.0085 0.056">
-                    <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
+                    <inertial pos="0 0.005 -0.015" mass="0.001" diaginertia="2.67e-8 4.27e-8 2.67e-8" />
diff --git a/robosuite/models/assets/robots/panda/robot.xml b/robosuite/models/assets/robots/panda/robot.xml
--- a/robosuite/models/assets/robots/panda/robot.xml
+++ b/robosuite/models/assets/robots/panda/robot.xml
+      <!-- Inertials: Franka's FER description (franka_description robots/fer/inertials.yaml, products of inertia
+           negated into MJCF's tensor convention). Joint armature: reflected rotor inertia,
+           motor_inertia * gear_ratio^2 (franka_description robots/fer/dynamics.yaml). -->
       <body name="link0" pos="0 0 0">
-        <inertial pos="0 0 0.05" mass="4" diaginertia="0.4 0.4 0.4"/>
+        <inertial pos="-0.0172 0.0004 0.0745" mass="2.3966" fullinertia="0.009 0.0115 0.0085 0 -0.002 0"/>
         <body name="link1" pos="0 0 0.333">
-          <inertial pos="0 0 -0.07" mass="3" diaginertia="0.3 0.3 0.3"/>
-          <joint name="joint1" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
+          <inertial pos="0.00033 -0.02204 -0.04762" mass="2.7907" fullinertia="0.01564782655 0.01439883526 0.00500443991 -5.31236e-06 3.676721e-05 0.00248480843"/>
+          <joint name="joint1" pos="0 0 0" axis="0 0 1" armature="0.6057" limited="true" range="-2.8973 2.8973" damping="0.1"/>
           <body name="link2" pos="0 0 0" quat="0.707107 -0.707107 0 0">
-            <inertial pos="0 -0.1 0" mass="3" diaginertia="0.3 0.3 0.3"/>
-            <joint name="joint2" pos="0 0 0" axis="0 0 1" limited="true" range="-1.7628 1.7628" damping="0.1"/>
+            <inertial pos="0.00038 -0.09211 0.01908" mass="2.542" fullinertia="0.01662427728 0.00462501261 0.01545124526 -3.086077e-05 -8.3594e-06 -0.0035589983"/>
+            <joint name="joint2" pos="0 0 0" axis="0 0 1" armature="0.6057" limited="true" range="-1.7628 1.7628" damping="0.1"/>
             <body name="link3" pos="0 -0.316 0" quat="0.707107 0.707107 0 0">
-              <inertial pos="0.04 0 -0.05" mass="2" diaginertia="0.2 0.2 0.2"/>
-              <joint name="joint3" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
+              <inertial pos="0.05152 0.01696 -0.02971" mass="2.2513" fullinertia="0.00631741992 0.00866285493 0.00657804051 -0.00097309955 -0.00292525834 -0.00093469224"/>
+              <joint name="joint3" pos="0 0 0" axis="0 0 1" armature="0.4625" limited="true" range="-2.8973 2.8973" damping="0.1"/>
               <body name="link4" pos="0.0825 0 0" quat="0.707107 0.707107 0 0">
-                <inertial pos="-0.04 0.05 0" mass="2" diaginertia="0.2 0.2 0.2"/>
-                <joint name="joint4" pos="0 0 0" axis="0 0 1" limited="true" range="-3.0718 -0.0698" damping="0.1"/>
+                <inertial pos="-0.05113 0.05825 0.01698" mass="2.2037" fullinertia="0.00784585566 0.00649543136 0.01003079917 0.00339591957 -0.00158704074 0.00181477884"/>
+                <joint name="joint4" pos="0 0 0" axis="0 0 1" armature="0.4625" limited="true" range="-3.0718 -0.0698" damping="0.1"/>
                 <body name="link5" pos="-0.0825 0.384 0" quat="0.707107 -0.707107 0 0">
-                  <inertial pos="0 0 -0.15" mass="2" diaginertia="0.2 0.2 0.2"/>
-                  <joint name="joint5" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
+                  <inertial pos="-5e-05 0.0373 -0.0928" mass="2.2855" fullinertia="0.02297014781 0.02095060919 0.00430606551 9.49345e-06 2.063156e-05 -0.00382345782"/>
+                  <joint name="joint5" pos="0 0 0" axis="0 0 1" armature="0.2055" limited="true" range="-2.8973 2.8973" damping="0.1"/>
                   <body name="link6" pos="0 0 0" quat="0.707107 0.707107 0 0">
-                    <inertial pos="0.06 0 0" mass="1.5" diaginertia="0.1 0.1 0.1"/>
-                    <joint name="joint6" pos="0 0 0" axis="0 0 1" limited="true" range="-0.0175 3.7525" damping="0.01"/>
+                    <inertial pos="0.06572 -0.00371 0.00153" mass="1.353" fullinertia="0.00087964522 0.00277796968 0.00286701969 0.00021487814 0.00011911662 -1.274322e-05"/>
+                    <joint name="joint6" pos="0 0 0" axis="0 0 1" armature="0.2055" limited="true" range="-0.0175 3.7525" damping="0.01"/>
                     <body name="link7" pos="0.088 0 0" quat="0.707107 0.707107 0 0">
-                      <inertial pos="0 0 0.08" mass="0.5" diaginertia="0.05 0.05 0.05"/>
-                      <joint name="joint7" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.01"/>
+                      <inertial pos="0.00089 -0.00044 0.05491" mass="0.35973" fullinertia="0.00019541063 0.00019210361 0.00017936256 -1.65231e-06 -1.48826e-06 1.31132e-06"/>
+                      <joint name="joint7" pos="0 0 0" axis="0 0 1" armature="0.2055" limited="true" range="-2.8973 2.8973" damping="0.01"/>
                       <body name="right_hand" pos="0 0 0.1065" quat="0.924 0 0 -0.383">
-                        <inertial pos="0 0 0" mass="0.5" diaginertia="0.05 0.05 0.05"/>
+                        <!-- flange: no mass of its own in Franka's description -->
+                        <inertial pos="0 0 0" mass="0.001" diaginertia="1e-6 1e-6 1e-6"/>
diff --git a/tests/test_robots/test_panda_inertials.py b/tests/test_robots/test_panda_inertials.py
new file mode 100644
+++ b/tests/test_robots/test_panda_inertials.py
@@ -0,0 +1,33 @@
+"""
+Tests that the Panda arm and the Panda gripper have physically possible inertials.
+
+Every mass element of a rigid body lies within the body's own geometry, so its radius of gyration
+sqrt(I_max / m) cannot exceed the largest distance from its center of mass to its geoms. Placeholder
+inertias break this (e.g. a 10 g fingertip with 0.01 kg m^2 has a 1 m radius of gyration), and MuJoCo's
+fluid model then turns them into meter-sized drag boxes.
+"""
+import numpy as np
+
+from robosuite.models.grippers import PandaGripper
+from robosuite.models.robots import Panda
+
+
+def _check_radius_of_gyration(model):
+    m = model.get_model(mode="mujoco")
+    for b in range(1, m.nbody):
+        geoms = np.flatnonzero(m.geom_bodyid == b)
+        if m.body_mass[b] <= 0 or geoms.size == 0:
+            continue
+        k = np.sqrt(m.body_inertia[b].max() / m.body_mass[b])
+        r = max(np.linalg.norm(m.geom_pos[g] - m.body_ipos[b]) + m.geom_rbound[g] for g in geoms)
+        assert k <= r, f"{m.body(b).name}: radius of gyration {k:.3f} m exceeds body extent {r:.3f} m"
+
+
+def test_panda_inertials():
+    _check_radius_of_gyration(Panda())
+    _check_radius_of_gyration(PandaGripper())
+
+
+if __name__ == "__main__":
+    test_panda_inertials()
+    print("Panda inertial tests completed.")
```
(Unchanged context lines of the two XML files are left out above; the exact patch is `fix.diff`, 175 lines.) Values: `evidence/franka_inertials.txt` (the two Franka files, read twice independently, identical) → `evidence/make_inertials.py` (frame rotations: hand v_gripper = Rz(+90°) v_hand because the hand meshes carry quat Rz(+90°) in `right_gripper`; right finger Rz(180°) because its meshes carry quat `0 0 0 1`; left finger and links copied, their frames equal Franka's, `kinematics.yaml` joint origins = robot.xml body pos/quat) → `evidence/inertials_mjcf.txt`. Armature: 4.206399e-5 × 120² = 0.6057 (j1–2), 3.211626e-5 × 120² = 0.4625 (j3–4), 3.211626e-5 × 80² = 0.2055 kg·m² (j5–7) (`franka_description/robots/fer/dynamics.yaml`, identical in `robots/fr3/dynamics.yaml`).

## upstream_status
Upstream head at fix time: `git -C pjl/fixes/runs/upstream fetch origin master` → FETCH_HEAD 5ce6643f3092639d08f7b0f90ed1c6a84f50552c = the pinned commit; nothing changed in the files of any part.
Related (GitHub search of issues/PRs for armature, inertia, inertial, Panda, fingertip; read only):
- #853 (open issue) "Panda fingertip inertia causes excessive air drag": the P4/P5 drag; also notes joint 5's ±80 N·m limit (Franka: 12 N·m). This fix removes the drag; the joint-5 limit is a separate defect, not part of this case, not changed.
- PR #855 (open, no review) "fix(panda): set fingertip inertia from the pad size": pads only, keeps 10 g, centres the inertial on the pad. This fix centres the pad inertial the same way (1 g) and also fixes the rest; it supersedes #855.
- #239 (closed) "Robot model precision": maintainer: "I don't think our model of the dynamics is very accurate", OSC compensates, a better model is welcome.
- #871/#872/#875 (open): Tiago placeholder inertias (same class, another robot; not touched). #859 (open): NullGripper mass. #662, #765 (merged): small inertial fixes (Sawyer shell inertia, GR1 duplicate inertial).
- Commit 241387d9 (2021-02-01, "update default gains for robot joints"): armature default 0.01 → 5.0/(i+1), no rationale.
- Franka side (not upstream of robosuite): `franka_description` `robots/fer/inertials.yaml` products of inertia have the CAD sign (+∫xy dm), not the URDF tensor sign; with the raw signs link4 violates the triangle inequality (`evidence/survey/sign_check.txt`, `evidence/make_inertials.py`). Not reported anywhere by this loop.

## tests
`pjl/fixes/ketchup_swap-F01/runs/tests/pytest.sh <tree> <log>`: upstream's CI invocation (`pytest` from the repo root, `NUMBA_DISABLE_JIT=1`; `MUJOCO_GL=egl` instead of osmesa; `PYTEST_ADDOPTS=--continue-on-collection-errors` because the environment lacks `h5py`), `PYTHONPATH=<tree>`, `CAP=6G pjl/capped.sh`, holding the PJL slot.
- Before (pinned 5ce6643f, `runs/tests/before.log`): 259 passed, 3 failed, 58 skipped, 2 collection errors.
- After (branch 7355a6bc, `runs/tests/after.log`): 260 passed, 3 failed, 58 skipped, 2 collection errors (the +1 passed is the new test). The pytest process then hung at interpreter exit on an X/GLX error (`X_GLXSwapBuffers`, renderer teardown, after the summary line) and was killed (`exit 143` in the log); the earlier run of the suite on the demo values of this branch (same renderer tests) exited normally with the same 259/3/58/2 as before, so the hang is the display teardown, not the change.
- The 3 failures and 2 errors are environmental and identical before and after: `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]` (mink missing), `test_mujoco_renderer` and `test_multiple_mujoco_renderer` (cv2), `test_action_playback.py`, `test_camera_transforms.py` (`h5py` missing).
- New test `tests/test_robots/test_panda_inertials.py`: fails on the pinned code (`AssertionError: robot0_link0: radius of gyration 0.316 m exceeds body extent 0.219 m`) and passes on the branch (`PYTHONPATH=<export> $PY tests/test_robots/test_panda_inertials.py`).
- Style (upstream's pre-commit pins, installed in `pjl/fixes/runs/style-venv` with uv): `black --check` (22.10.0) and `isort --check-only` (5.13.2) on the new test: unchanged; `flake8 --select=E9,F63,F7,F82` and `flake8 --max-line-length=127`: clean. The XML assets are excluded from black/isort by `pyproject.toml`; both files parse (`xml.dom.minidom`).

## generality
Where the situation occurs (a robot or gripper model with placeholder inertials and/or no own armature), found by compiling every registered robot and gripper model (`evidence/survey_models.py`, `PYTHONPATH=<export> $PY survey_models.py OUT.json`, without and with the fix: `evidence/survey/models_{without,with}.{txt,json}`; "impossible" = bodies with radius of gyration k > r, the largest distance from the COM to the body's own geoms):
- Panda arm (robot.xml; used by Panda, PandaOmron, PandaDexRH, PandaDexLH): without 7 impossible bodies (worst link7 k/r 2.63, 0.775 m drag boxes), armature 5…0.714; with: 0 (worst k/r 0.40), armature 0.606/0.606/0.463/0.463/0.205/0.205/0.205. Covered.
- PandaGripper (on any arm): without 5 impossible bodies (pads k/r 36, 2.449 m boxes); with 0 (worst 0.54, pad box 0.016 m). Covered.
- Other robots: generic armature 5/(i+1) on Sawyer, IIWA, UR5e, Kinova3, Jaco, XArm7, GR1*, Spot*, Tiago; Baxter sets 0.01. Impossible inertials also on Sawyer (4 bodies, e.g. screen k/r 10), Jaco (1), Tiago (25; upstream #871/#872), RethinkGripper (4, fingertips 2.449 m boxes), SuctionGripper (1), WipingGripper (1, 1.414 m box). Not covered: they are other robots' model data, need their own manufacturer data, and are outside this case; the fix leaves them bit-identical (rows identical without/with: `diff` of the non-Panda survey rows is empty). Worth separate cases (same class).
- Run spread (`evidence/envs.py`: one episode, 200 control steps = 10 s, smooth seeded sinusoidal actions, `seed=0` passed to `suite.make`; `evidence/driver.py`: each run a fresh process on the export, interleaved without/with, 5 repeats, more for the cost (`## cost`); `evidence/envs/envs.jsonl`, summary `evidence/envs/envs_table.md`):
  - Fix active (16 configs: Lift, Stack, PickPlaceCan, NutAssemblySquare, Door, Wipe, ToolHang with Panda; TwoArmLift and TwoArmPegInHole with Panda+Panda; Lift with Panda under OSC_POSITION, JOINT_POSITION, JOINT_TORQUE, IK_POSE; PandaOmron; PandaDexRH; Sawyer with PandaGripper): 0 MuJoCo warnings and no NaN in every run with and without; largest fluid force on a robot dof falls from 8.6–24.5 N·m to 0.0006–0.0014 N·m in the default-controller Panda environments with the Panda gripper (Lift, Stack, PickPlaceCan, NutAssemblySquare, Door, ToolHang, TwoArmLift), and to 0.0000–0.034 N·m in the others (TwoArmPegInHole 0.23 → 0.006, IK_POSE 81 → 0.034, PandaOmron 59 → 0.032); Wipe 0.80 → 0.72 N·m and Sawyer@PandaGripper 7.3 → 5.0 N·m keep the drag of WipingGripper's and Sawyer's own placeholders; control steps with an arm actuator at its limit fall (e.g. TwoArmLift 20 → 0, PandaOmron 57 → 12, PandaDexRH 27 → 0, PickPlaceCan 5 → 0).
  - Fix not active (8 configs: Lift with Sawyer, IIWA, UR5e, Kinova3, Jaco, XArm7; Door with Sawyer; TwoArmLift with Baxter): state hash over qpos and qvel at every control step identical without and with the fix, in every repeat (bit-identical trajectories).
  - Lift:Panda:JOINT_VELOCITY fails to construct both without and with the fix (`AttributeError: property 'torque_compensation' of 'JointVelocityController' object has no setter`, `evidence/envs/pass1.jsonl`): an unrelated upstream defect.
- The case's own scene (LIBERO, OnTheGroundPanda = Panda arm + PandaGripper): seeds 0–9 with the fix all succeed (`## correctness`).

## cost
Limit: `runtime_limit_pct` 5 %.
This scene: `evidence/cost_scene.sh` = `python3 sim/tools/run.py --seed S --out runs/cost/<side>_sS_rR --base pjl/cases/ketchup_swap-R01/base.diff [--diff pjl/fixes/ketchup_swap-F01/fix.diff] --no-log`, seeds 0–9, interleaved (order without/with alternates per repeat), 5 repeats (100 runs; repeats 4–5 with `R0=4 REPS=5`); every value in `evidence/cost_scene.md` (`evidence/cost_table.py runs/cost`).
- wall_s: median without 9.11 s, with 8.75 s (−3.90 %); range without 6.81–11.84 s, with 6.88–11.65 s; noise: median per-seed max−min over the 5 repeats of the same side 4.34 s. Paired (same seed and repeat, adjacent runs) difference: median −1.97 %, bootstrap 95 % CI −4.23 … +0.50 % (`evidence/cost_ci.py runs/cost`, n = 50): below the 5 % limit with the noise resolved. (The difference of the side medians, −3.90 %, has a 95 % CI of −18 … +16 % because the run-to-run noise (6.8–11.8 s for the same work) is large; pairing adjacent runs of the same seed removes the slow drifts of machine load, so the paired estimate is the one that resolves the limit.)
- peak_rss_mb: median without 2988.2 MB, with 2990.5 MB (+0.08 %); paired median +1.75 MB (+0.06 %); per-seed repeat spread 27 MB.
Other environments (fresh process per run: import, model build, 10 s episode; `evidence/envs/envs_cost.md` lists every wall_s value, `evidence/envs/envs_simtime.md` the episode-only time):
- First pass, 5 interleaved pairs per config (`evidence/envs/envs.jsonl`): fix active, 16 configs: per-config median wall_s difference −3.5 … +2.9 %; fix not active (bit-identical), 8 configs: −1.7 … +5.3 % (Door:Sawyer, the same computation on both sides): with 5 pairs the per-config noise is about ±5 %, too large to resolve the limit, so repeats were added on every active config (`envs_more.jsonl`: 10 pairs on Lift, PickPlaceCan, TwoArmLift, Sawyer@PandaGripper and on Door:Sawyer as a noise reference; `envs_more2.jsonl`: 15 pairs on the other 12 active configs; `envs_more3.jsonl`: 20 pairs on PickPlaceCan, NutAssemblySquare, TwoArmPegInHole, PandaOmron; `envs_more4.jsonl`: 30 pairs on TwoArmPegInHole and PandaOmron), all interleaved as above.
- Final, all runs (`python3 evidence/envs_ci.py envs.jsonl envs_more.jsonl envs_more2.jsonl envs_more3.jsonl envs_more4.jsonl` → `evidence/envs/envs_ci.md`: per config the median paired wall_s and sim_s difference with a bootstrap 95 % CI): every one of the 16 active configs (15–70 pairs each) has a median paired wall_s difference between −3.3 % and +2.5 % and a 95 % CI upper bound ≤ +4.7 % (largest: PandaDexRH +1.7 % [−0.3 … +4.7], 20 pairs; TwoArmPegInHole +0.9 % [−1.4 … +2.4] and PandaOmron +0.8 % [−0.8 … +3.1], 70 pairs): within the 5 % limit everywhere, with the noise resolved. Pooled over the 455 active pairs: +0.34 % [−0.33 … +0.97]; over the 50 inactive (bit-identical) pairs: −1.58 % [−2.49 … +0.18] (`evidence/envs/envs_pooled.txt`). 1010 runs in total: 0 MuJoCo warnings, 0 NaN, one state hash per config and side.
Peak RSS: scene median 2988 vs 2991 MB (+0.08 %, within the 27 MB repeat spread); other environments per-config median peak RSS difference −1.9 … +1.1 % over all runs (inactive configs show the same range: noise). No memory cost.
Why there is no cost: the fix changes numbers in two model files; model size, number of bodies, joints, geoms and constraints are unchanged, so the per-step work is the same; solver iterations in this scene: median 7 → 8, max 25 → 25 (`evidence/log_side.txt`).

## correctness
Key measurement (`evidence/key/measurements.json` = the case's `evidence/analyze.py` on `pjl/cases/ketchup_swap-R01/runs/as_is` and `runs/fixed`, seed 0; `$RUN --seed 0 --out runs/fixed --base pjl/cases/ketchup_swap-R01/base.diff --diff pjl/fixes/ketchup_swap-F01/fix.diff`):
- physics steps at a torque limit: as is joint 2 / joint 6: 26 / 43; fixed: 0 / 0 (demo: 5 / 0). Max |τ6| 12.0 (on the limit) → 11.13 N·m; max |τ2| 80.0 → 77.6 N·m.
- same as-is motion, inertial torque M(q)q̈ max at joint 6: 13.97 N·m (as-is model) → 2.56 N·m (fixed model); τ6 peak-to-peak 0.4–1.4 s: 9.65 → 2.17 N·m.
- air drag on the same motion, max over joints: as is 0.61/1.50/0.53/1.57/0.24/1.60/0.07 N·m → fixed 0.0017/0.0015/0.0013/0.0009/0.0001/0.0001/0.0000 N·m. Equivalent drag boxes: pad 2.449 m → 0.016 m, link1 0.775 m → 0.238 m, hand 1.483 m → 0.174 m.
- M_ii(q0): 7.25/5.01/3.40/2.87/1.51/1.22/0.91 → 1.39/1.95/1.32/1.29/0.22/0.24/0.21 kg·m².
- median grip-site tracking error during the replay 19.31 → 19.05 mm; the same commands move the hand on another path (max difference 80.4 mm), as in the case.
Physics of the change:
- Armature: MuJoCo's armature is "inertia of the spinning body multiplied by the square of the gear ratio" [S5]; Franka's motor_inertia and gear_ratio give 0.6057/0.4625/0.2055 kg·m² [S3]. Under Franka's torque control the link side may feel less (FR3 armature identified in torque control: 0.195/0.074 [S4], with the same motors and gears as FER per `robots/fr3/dynamics.yaml`), so N²·I_rotor is an upper bound, documented and physically defined; chosen because it is the FER's own manufacturer data in MuJoCo's definition. Sensitivity with 0.195/0.074 instead (`runs/sens_fr3_armature.diff`, `evidence/sens_fr3/measurements.json`): physics steps at a torque limit 0 / 0 (joints 2 / 6), max |τ6| 5.39 N·m, inertial torque at joint 6 on the as-is motion 1.23 N·m, drag unchanged (0.0001 N·m at joint 6); but the open-loop replay (commands recorded closed-loop on the as-is model) then misses the grasp: success 0, ketchup left at its start (0.150, 0.030) m (`$RUN --seed 0 --out runs/sens_fr3 --base pjl/cases/ketchup_swap-R01/base.diff --diff runs/sens_fr3_armature.diff`, state hash 2eb28b031b4d). So the case's measured defects (saturation, drag) are removed with either value, while an open-loop replay's outcome depends on the armature value; this is a property of replaying fixed commands, not evidence for either value. The fix keeps the manufacturer value, as the demo accepted with `BASE yes`.
- Inertials: every Panda/PandaGripper body has k ≤ r (k/r ≤ 0.54; as is up to 36) (`evidence/survey/models_with.txt`); every principal-moment triple satisfies A + B ≥ C (`make_inertials.py` checks it; with Franka's raw signs link4 fails by 1.1e-3 kg·m²). COM vs the uniform-density centroid of the body's own collision mesh (`evidence/frame_check.py`, `evidence/survey/frames_{without,with}.txt`): links 13.6–28.1 mm, hand 12.9 mm (as is 146 mm), fingers 3.8 mm (as is 28.8 mm; demo's franka_ros values 26.6 mm). Off-diagonal products of inertia vs the mesh tensor about the same COM: cos +1.00 on links 1–5, +0.62 link 6, +0.46 link 7 (tiny values) after negation, −1.00 with the raw signs (`evidence/survey/sign_check.txt`). Hand principal axes in robosuite's frame match the mesh (largest moment about y, smallest about x: `evidence/survey/hand_axes_with.txt`), which checks the 90° rotation.
- Masses (sum of the XML values): link0 4.0 → 2.40 kg; links 1–7 14.0 → 13.79 kg; flange + hand + fingers + pads 0.5 + 0.3 + 0.2 + 0.02 = 1.02 → 0.001 + 0.654 + 0.058 + 0.002 = 0.72 kg.
Side effects:
- This scene, seeds 0–9 (`evidence/seeds.md`, from the cost runs): success 10/10 both; first_success_step identical per seed (145–147); final ketchup–basket distance 34.6–35.3 → 27.1–28.7 mm; state hashes equal over all repeats (deterministic).
- Seed 0 log (`evidence/log_side.py`, `evidence/log_side.txt`): MuJoCo warnings 0 both; solver iterations median 7 → 8, max 25 → 25; max kinetic energy 2.90 → 0.88 J (less inertia to move); ketchup max height 0.290 → 0.283 m; gripper opening range unchanged (0.032–0.080 m).
- Joint accelerations above Franka's ddq_max: 8 → 42 physics steps (`measurements.json` `steps_over_ddq_max_*`; demo 40): the recorded commands step abruptly and a lighter arm follows faster; robosuite does not enforce ddq_max (the real controller rejects such commands), so this is the commands, not the model (Judge's open doubt, same as with the demo).
- Other environments: no warnings, no NaN (`## generality`). The largest Panda joint acceleration rose in some random-action runs (e.g. PandaOmron 36 → 234 rad/s²); `evidence/qacc_probe.py` shows it is joint 4 being driven onto its joint limit by the random commands in both runs (limit constraint active, no contact; `evidence/envs/qacc_pandaomron.txt`): a lighter arm reaches and stops at the limit harder, not an instability.
- No new unreal behaviour found: the fix removes impossible inertias and drag, and gives the arm Franka's own masses.

## interactions
Earlier approved fixes: none (`pjl/history.md (not included)` has no entry; `pjl/current.diff` absent). Shared code: none.
New current version: `python3 sim/tools/run.py --seed 0 --out runs/current --base pjl/fixes/ketchup_swap-F01/current.diff --no-log` → state hash 70efb02909c0…, identical to base + fix.diff (`runs/fixed`), success 1; the key measurement is therefore the one in `## correctness`.

## video
`evidence/key.mp4`: `python3 sim/tools/video.py pjl/cases/ketchup_swap-R01/runs/as_is pjl/fixes/ketchup_swap-F01/runs/fixed --out pjl/fixes/ketchup_swap-F01/evidence/key.mp4 --cam wide --t0 3.8 --t1 8.6 --labels "as is" "fixed"` (the case's camera, seed and window), 0.30 MB (300747 bytes; limit 3 MB), 241 frames, 1280×480, 4.8 s; left as is, right with the fix (not the demo correction).

## balance
No knob, flag, gate or new code path: the fix changes numbers in the two Panda model files (data the model was missing), plus one 33-line test. Traded: generality across robots (changing the shared default `5/(i+1)`, fixing Sawyer/Rethink/Tiago placeholders) for evidence: only the Panda arm and gripper have manufacturer data in hand, so only they change; the other robots stay bit-identical and are listed as their own future cases. Kept from the demo: armature at N²·I_rotor (manufacturer data, MuJoCo's definition) rather than a torque-control identification of another robot (FR3), with the sensitivity shown. Added over the demo, each for a measured need: official instead of franka_ros inertials (link1 k/r 1.75 → 0.38, a 1.30 m drag box removed), the sign conversion (link4 otherwise not physical), link0 (same placeholder, matters on PandaOmron), pad inertial at the pad centre.

## pr_text
Use Franka's inertials and reflected rotor inertia for the Panda arm and gripper

## What this does
Fixes the air-drag part of #853 (the joint-5 torque limit raised there is not touched). (🐛 Bug)

The Panda model has placeholder dynamics: round-number link inertials (e.g. link1 3 kg with I = 0.3 kg·m², link7 0.5 kg with 0.05), a hand inertial 0.17 m outside the hand, 10 g fingertip pads with I = 0.01 kg·m² (radius of gyration 1 m), and no joint armature, so every joint gets the generic `RobotModel` default `5.0 / (i + 1)` = 5.0 … 0.71 kg·m². Franka's reflected rotor inertia is 0.61 … 0.21 kg·m². Two consequences:
- The arm is several times harder to accelerate than the real one (joint-space inertia at the wrist 1.51/1.22/0.91 vs 0.22/0.24/0.21 kg·m²), so OSC needs torques the real arm does not: on a LIBERO pick-and-place replay the wrist (joint 6) sits on its 12 N·m limit for 43 physics steps and joint 2 on its limit for 26; with real inertia, 0 and 0.
- MuJoCo's fluid model sizes each body's drag box from its inertia, so the placeholder inertias become 0.8–2.45 m boxes: up to 1.6 N·m of air drag on joint 6 and 9–25 N·m on a robot dof in standard environments (Lift, Stack, Door, TwoArmLift, ...); with real inertias < 0.002 N·m.

This PR only changes data in the two Panda model files:
- `robots/panda/robot.xml`: link0–link7 inertials from Franka's official description (`franka_description` `robots/fer/inertials.yaml`); joint armature = `motor_inertia * gear_ratio**2` from `robots/fer/dynamics.yaml` (0.6057, 0.6057, 0.4625, 0.4625, 0.2055 ×3 kg·m²), which takes precedence over the generic default; the flange body made nearly massless (it has no mass of its own in Franka's description).
- `grippers/panda_gripper.xml`: hand and finger inertials from `end_effectors/franka_hand/inertials.yaml`, rotated into robosuite's body frames; the fingertip pad bodies get 1 g centred on the pad box (their mass is part of Franka's 29 g finger; cf. #855).
- Note: Franka's `inertials.yaml` gives the products of inertia with the opposite sign of the URDF/MJCF tensor convention (checked against each link's mesh; with the raw signs link4 violates the triangle inequality), so they are negated.

The generic default `5.0 / (i + 1)` is unchanged; other robots and grippers are unaffected (bit-identical trajectories). Panda, PandaOmron, PandaDexRH/LH and any arm using `PandaGripper` pick the change up automatically.

## How it was tested
- Added `tests/test_robots/test_panda_inertials.py`: every Panda/PandaGripper body's radius of gyration lies within the body (fails on master: link0 0.316 m > 0.219 m; passes here). The full suite gives the same results before and after.
- Every Panda body now has a physically possible inertia (radius of gyration / body extent ≤ 0.54, was up to 36); centres of mass lie 4–28 mm from the centroids of the collision meshes (hand was 146 mm off).
- 16 environment/controller configurations with the Panda arm or gripper (Lift, Stack, PickPlaceCan, NutAssemblySquare, Door, Wipe, ToolHang, TwoArmLift, TwoArmPegInHole; OSC_POSE/OSC_POSITION/JOINT_POSITION/JOINT_TORQUE/IK_POSE; PandaOmron, PandaDexRH, Sawyer with PandaGripper): no MuJoCo warnings, no more actuator-limit hits than before (often far fewer, e.g. TwoArmLift 20 → 0 control steps), robot air drag from 9–25 N·m to < 0.002 N·m in the default Panda environments (< 0.04 N·m in all; Wipe and Sawyer+PandaGripper keep the drag of the WipingGripper's and Sawyer's own placeholders). 8 configurations with other robots: bit-identical.
- Run time: no change beyond noise (pooled over the 16 configurations +0.34 %, 95 % CI −0.33 … +0.97 %, every configuration's upper bound below +5 %; LIBERO pick-and-place scene −2.0 %, 95 % CI −4.2 … +0.5 %); memory unchanged.

## How to checkout & try? (for the reviewer)
```bash
pytest -sx tests/test_robots/test_panda_inertials.py
python -c "import robosuite as s; e=s.make('Lift', robots='Panda', has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False); m=e.sim.model; print(m.dof_armature[:7], m.body_mass[:12])"
```
