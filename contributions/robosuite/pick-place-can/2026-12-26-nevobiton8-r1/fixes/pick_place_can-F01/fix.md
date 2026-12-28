# Fix pick_place_can-F01

## case
pick_place_can-R01, kept parts:
- P1 no delay between the close command and the finger motion: fixed (`GripperModel.delay`, 0.2 s for the Franka Hand).
- P2 the fingers close too fast: fixed (finger damping 100 -> 410 N s/m, position gain 1000 -> 10000 N/m, force limit unchanged).
- P3 the fingers are not coupled: not in this fix. It is carried by another fix of the same contributor, `plate_push_swap-F01`, which couples the fingers of four grippers and goes to robosuite as its own pull request (the human's HOLD of 2026-12-27). The first version of this fix, with the coupling, is in `runs/pass1`.

BASE yes: `demo.diff` was the starting point. Kept: where it acts, the gain. Left out: the coupling (above). Changed: the delay is in seconds instead of 4 control steps, is dropped at a reset, holds for closing and opening alike, and sits in the gripper controller for any gripper; damping 410 instead of 435 (measured 92 mm/s, `demo.diff` 87; real hands 92-93); the command ramp is shortened (see correctness).

## level
Cause: robosuite's description of the Franka Hand (drive parameters) and its gripper controller, which has no notion of a delay.
- engine | not the cause: MuJoCo does what the model says. It has had an actuator `delay` since 3.5.0 ([changelog](https://github.com/google-deepmind/mujoco/blob/3.9.0/doc/changelog.rst), [Delays](https://github.com/google-deepmind/mujoco/blob/3.9.0/doc/modeling.rst)), so nothing is to be fixed there; no engine clone was made.
- model file with the engine's own `delay` | tried (`evidence/diffs/native.diff`): the same start and speed as this fix (`evidence/ablation.txt`, native_24 and native_28, measured again on this version). Not chosen: (1) robosuite supports `mujoco>=3.3.0`, and robocasa's setup.py pins 3.3.1, where the attribute is a schema error (tried on 3.3.1: "unrecognized attribute: 'delay'"), so every Panda model would fail to load; (2) `mj_resetData` fills the history with zeros, which means "closed" for this hand: after a reset it closes from 41.7 to 23.4 mm in 0.2 s although told to open (with this fix it opens to 58.6 mm, as is 59.6 mm; `scripts/reset_open.py`).
- simulator core | chosen for the delay: `SimpleGripController` applies each command `delay` seconds later; the value is a property of the gripper model, default 0.
- model defaults | chosen for the speed: damping and gain are properties of this hand, so they live in `panda_gripper.xml`. This is not a global default of the simulator: only the Franka Hand changes.
- special case | none.

## patch
Branch `pjl/pick_place_can-F01` in `pjl/fixes/runs/upstream`, commit 87a12e9feeb4efeb7d62177e8b054ecb3b8e0026, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. Author and committer: Nevo Biton <46481952+nevobiton8@users.noreply.github.com>; no trailers. Against the first version it only lacks the joint equality and the test's check that the fingers mirror each other. `fix.diff` = `current.diff` = the branch's change.
```diff
diff --git a/docs/modeling/robot_model.rst b/docs/modeling/robot_model.rst
index 71673dad..3090df7b 100644
--- a/docs/modeling/robot_model.rst
+++ b/docs/modeling/robot_model.rst
@@ -48,6 +48,7 @@ The ``GripperModel`` class serves as a direct intermediary class that reads in i
 
   .. automethod:: format_action
   .. autoproperty:: speed
+  .. autoproperty:: delay
   .. autoproperty:: dof
   .. autoproperty:: init_qpos
   .. autoproperty:: _important_sites
diff --git a/robosuite/controllers/parts/gripper/simple_grip.py b/robosuite/controllers/parts/gripper/simple_grip.py
index 359b5ebc..c2d554a3 100644
--- a/robosuite/controllers/parts/gripper/simple_grip.py
+++ b/robosuite/controllers/parts/gripper/simple_grip.py
@@ -1,5 +1,7 @@
 """This is a controller that controls the fingers / grippers to do naive gripping. No matter how many fingers the gripper has, they all move in the same direction."""
 
+from collections import deque
+
 import numpy as np
 
 from robosuite.controllers.parts.gripper.gripper_controller import GripperController
@@ -53,6 +55,8 @@ class SimpleGripController(GripperController):
         interpolator (Interpolator): Interpolator object to be used for interpolating from the current joint position to
             the goal joint position during each timestep between inputted actions
 
+        delay (float): Time (in seconds) between a command and its effect on the actuators
+
         **kwargs: Does nothing; placeholder to "sink" any additional arguments so that instantiating this controller
             via an argument dict that has additional extraneous arguments won't raise an error
 
@@ -73,6 +77,7 @@ class SimpleGripController(GripperController):
         qpos_limits=None,
         interpolator=None,
         use_action_scaling=True,
+        delay=0.0,
         **kwargs,  # does nothing; used so no error raised when dict is passed with extra terms used previously
     ):
         super().__init__(
@@ -104,6 +109,10 @@ class SimpleGripController(GripperController):
         # action scaling
         self.use_action_scaling = use_action_scaling
 
+        # commands that have not reached the actuators yet, one per simulation step
+        self.delay_steps = int(round(delay / self.model_timestep))
+        self.pending_commands = None
+
         # initialize
         self.goal_qvel = None
 
@@ -181,6 +190,12 @@ class SimpleGripController(GripperController):
             weight = 0.5 * (ctrl_range[:, 1] - ctrl_range[:, 0])
             self.vels = bias + weight * desired_qvel
 
+        # Apply the command from @delay ago. The first command after a reset has no predecessor, so it acts at once
+        if self.pending_commands is None:
+            self.pending_commands = deque([self.vels] * self.delay_steps)
+        self.pending_commands.append(self.vels)
+        self.vels = self.pending_commands.popleft()
+
         # Always run superclass call for any cleanups at the end
         super().run_controller()
         return self.vels
@@ -190,6 +205,7 @@ class SimpleGripController(GripperController):
         Resets joint position goal to be current position
         """
         self.goal_qvel = self.joint_vel
+        self.pending_commands = None
 
         # Reset interpolator if required
         if self.interpolator is not None:
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb946348..47a1649d 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -7,8 +7,8 @@
         <mesh name="finger_vis2" file="meshes/panda_gripper/finger_longer.stl" />
     </asset>
     <actuator>
-        <position ctrllimited="true" ctrlrange="0.0 0.04" joint="finger_joint1" kp="1000" name="gripper_finger_joint1" forcelimited="true" forcerange="-20 20"/>
-        <position ctrllimited="true" ctrlrange="-0.04 0.0" joint="finger_joint2" kp="1000" name="gripper_finger_joint2" forcelimited="true" forcerange="-20 20"/>
+        <position ctrllimited="true" ctrlrange="0.0 0.04" joint="finger_joint1" kp="10000" name="gripper_finger_joint1" forcelimited="true" forcerange="-20 20"/>
+        <position ctrllimited="true" ctrlrange="-0.04 0.0" joint="finger_joint2" kp="10000" name="gripper_finger_joint2" forcelimited="true" forcerange="-20 20"/>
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
diff --git a/robosuite/models/grippers/gripper_model.py b/robosuite/models/grippers/gripper_model.py
index 5ebe18b3..b015c0d5 100644
--- a/robosuite/models/grippers/gripper_model.py
+++ b/robosuite/models/grippers/gripper_model.py
@@ -61,6 +61,16 @@ class GripperModel(MujocoXMLModel):
         """
         return 0.0
 
+    @property
+    def delay(self):
+        """
+        How long a command takes to reach the gripper's actuators
+
+        Returns:
+            float: Delay (in seconds)
+        """
+        return 0.0
+
     @property
     def dof(self):
         """
diff --git a/robosuite/models/grippers/panda_gripper.py b/robosuite/models/grippers/panda_gripper.py
index 738d49f9..9f08491a 100644
--- a/robosuite/models/grippers/panda_gripper.py
+++ b/robosuite/models/grippers/panda_gripper.py
@@ -25,6 +25,11 @@ class PandaGripperBase(GripperModel):
     def init_qpos(self):
         return np.array([0.020833, -0.020833])
 
+    @property
+    def delay(self):
+        # Fixed part of the time between a command and the first finger motion in logs of real Franka Hands
+        return 0.2
+
     @property
     def _important_geoms(self):
         return {
@@ -59,7 +64,7 @@ class PandaGripper(PandaGripperBase):
 
     @property
     def speed(self):
-        return 0.2
+        return 0.5
 
     @property
     def dof(self):
diff --git a/robosuite/robots/robot.py b/robosuite/robots/robot.py
index a30c99bf..ef30969c 100644
--- a/robosuite/robots/robot.py
+++ b/robosuite/robots/robot.py
@@ -967,6 +967,7 @@ class Robot(object):
                 self.part_controller_config[gripper_name]["naming_prefix"] = self.robot_model.naming_prefix
                 self.part_controller_config[gripper_name]["ndim"] = self.gripper[arm].dof
                 self.part_controller_config[gripper_name]["policy_freq"] = self.control_freq
+                self.part_controller_config[gripper_name]["delay"] = self.gripper[arm].delay
                 self.part_controller_config[gripper_name]["joint_indexes"] = {
                     "joints": self._ref_joints_indexes_dict[gripper_name],
                     "actuators": self._ref_joint_gripper_actuator_indexes[arm],
diff --git a/tests/test_grippers/test_panda_gripper.py b/tests/test_grippers/test_panda_gripper.py
index 7b785a71..219ca396 100644
--- a/tests/test_grippers/test_panda_gripper.py
+++ b/tests/test_grippers/test_panda_gripper.py
@@ -2,6 +2,9 @@
 Tests panda gripper on grabbing task
 """
 
+import numpy as np
+
+import robosuite
 from robosuite.models.grippers import GripperTester, PandaGripper
 
 
@@ -24,6 +27,50 @@ def panda_gripper_tester(render, total_iters=1, test_y=True):
     tester.close()
 
 
+def test_panda_gripper_timing():
+    """
+    The fingers start 0.2 s after a command, at any control frequency, and move at the speed of the real Franka Hand (at
+    most 50 mm/s each). A reset drops the commands still under way.
+    """
+    for control_freq in (10, 20, 50):
+        env = robosuite.make(
+            "Lift",
+            robots="Panda",
+            has_renderer=False,
+            has_offscreen_renderer=False,
+            use_camera_obs=False,
+            control_freq=control_freq,
+        )
+        env.reset()
+        robot = env.robots[0]
+        fingers = []
+
+        def run(command, seconds):
+            action = np.zeros(env.action_dim)
+            action[-1] = command
+            fingers.clear()
+            for _ in range(int(round(seconds * control_freq))):
+                env.step(action)
+                fingers.append(env.sim.data.qpos[robot._ref_gripper_joint_pos_indexes["right"]].copy())
+            return np.array(fingers)
+
+        opened = run(-1, 1.0)[-1]
+        assert opened[0] > 0.039
+        closing = run(1, 0.6)
+        steps = int(round(0.2 * control_freq))
+        assert np.allclose(closing[:steps], opened, atol=2e-4)
+        assert closing[steps, 0] < opened[0] - 5e-4
+        speed = (closing[steps, 0] - closing[-1, 0]) * control_freq / (len(closing) - 1 - steps)
+        assert 0.044 < speed < 0.05
+
+        # the close command given last must not act after the reset
+        run(-1, 1.0)
+        run(1, 0.1)
+        env.reset()
+        assert np.all(np.diff(run(-1, 0.3)[:, 0]) > -1e-4)
+        env.close()
+
+
 if __name__ == "__main__":
     panda_gripper_tester(True, 20, True)
     panda_gripper_tester(True, 20, True)
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`git fetch origin master`, again on 2026-12-27). Searched (first version, 2026-12-26) robosuite issues and PRs for "gripper delay", "gripper latency", "actuator delay", "gripper speed", "gripper damping", "panda gripper": none about these two parts.


Open PRs on the same file, checked again on the new branch (`evidence/open_prs.txt`; heads of 2026-12-27, unchanged since the day before):
- [#855](https://github.com/ARISE-Initiative/robosuite/pull/855) (fingertip inertia) | applies cleanly.
- [#888](https://github.com/ARISE-Initiative/robosuite/pull/888) (torsional friction of the pads) | applies cleanly; different attribute, different lines.
- [#878](https://github.com/ARISE-Initiative/robosuite/pull/878) (Franka's inertials) | textual conflict in `panda_gripper.xml`: its new finger inertials are the lines next to our joint damping. With both sides kept (878 + 888 + this fix) closing starts at 0.202 s at 92-93 mm/s, opening from the can at 0.306 s, seed 24 succeeds and seed 28 fails, as with this fix alone.
- 855, 878 and 888 conflict with each other in that file also without this fix (2026-12-26; independent of this fix).
- [#868](https://github.com/ARISE-Initiative/robosuite/pull/868) (fresh controllers after restoring a state) | applies cleanly. It rebuilds the controllers, which also clears the pending commands (read from its diff, not run).
- `plate_push_swap-F01` (finger coupling, [#892](https://github.com/ARISE-Initiative/robosuite/pull/892)) | see interactions.

## tests
`suite.py` on the whole suite in one process does not finish here (first version: the process grows about 150 MB per test and is killed at the container's 2.3 GB, on both versions alike). Therefore the same comparison in small groups:
`MUJOCO_GL=egl python3 pjl/fixes/pick_place_can-F01/evidence/scripts/suite_groups.py pjl/fixes/runs/upstream pjl/pick_place_can-F01 5ce6643f3092639d08f7b0f90ed1c6a84f50552c <PY> OUT.json` (runs `pjl/suite.py --against` per group). `<PY>` is `runs/env-mink/bin/python`: the packages of the scene's environment (MuJoCo 3.9.0) plus mink 0.0.5, which the GR1 tests need, and numpy 1.26, which mink 0.0.5 needs.

Result on this version (`evidence/tests.txt`): 320 upstream tests; 257 passed, 61 skipped, 2 not run to the end (killed for memory; `suite.py` lists them as `hung`), before and after; changed: none. (The group with the new test was repeated without it, because the test does not exist before the fix: 7 passed on both.)
The 2 killed tests loop over all environments. Split per environment and robot (`evidence/scripts/env_tests.py`; the determinism test without camera images): 83 of 84 pass before (the pinned commit, run for the first version) and after (run again); `TwoArmTransport` with two Sawyers and cameras is killed for memory (exit -9) on both and counts as not run.

New: `test_panda_gripper_timing` (start delay at 10, 20 and 50 Hz, speed, reset). It passes with the fix and fails without it.
Style: black 22.10.0 and isort 5.13.2, the versions of `.pre-commit-config.yaml`: no changes on the 5 changed Python files.

## generality
Where it occurs: every use of the Franka Hand (`PandaGripper`, `PandaGripperBase`, one model file): the default gripper of `Panda` and `PandaOmron` in all environments, and any other arm with `gripper_types="PandaGripper"`. Found with `grep -rn "PandaGripper\|panda_gripper"` and `grep -rn default_gripper -A3 robosuite/models/robots`. All composite controllers end in `SimpleGripController.run_controller`, so all are covered. A gripper that the user configures as `JOINT_POSITION` instead of `GRIP` ignores the delay (no shipped configuration does this for the Panda).

The condition is the gripper model itself: `delay` is 0.2 for the Franka Hand and 0 for all others. Other grippers may also have a delay, but there is no measurement of them here, so they are left as they are; a value can be added with one property.

`bash evidence/scripts/survey_all.sh <export as is> <export fixed> OUT PY`, 3 s episodes with seeded actions, 20 Hz (closing in free air):

| environment with a Franka hand | as is | with the fix | warnings |
|---|---|---|---|
| Lift:Panda | start 0.078 s, 153.7 mm/s, offset 0.145 mm | start 0.203 s, 92.6 mm/s, offset 0.123 mm | 0 / 0 |
| Stack:Panda | start 0.078 s, 153.6 mm/s, offset 0.151 mm | start 0.203 s, 92.6 mm/s, offset 0.126 mm | 0 / 0 |
| PickPlace:Panda | start 0.078 s, 153.6 mm/s, offset 0.154 mm | start 0.203 s, 92.6 mm/s, offset 0.137 mm | 0 / 0 |
| NutAssemblySquare:Panda | start 0.078 s, 153.6 mm/s, offset 0.151 mm | start 0.203 s, 92.6 mm/s, offset 0.126 mm | 0 / 0 |
| Door:Panda | start 0.078 s, 153.6 mm/s, offset 0.13 mm | start 0.203 s, 92.6 mm/s, offset 0.086 mm | 0 / 0 |
| ToolHang:Panda | start 0.078 s, 153.7 mm/s, offset 0.145 mm | start 0.203 s, 92.6 mm/s, offset 0.123 mm | 0 / 0 |
| Lift:PandaOmron | start 0.078 s, 153.6 mm/s, offset 0.1 mm | start 0.203 s, 92.6 mm/s, offset 0.1 mm | 0 / 0 |
| TwoArmLift:Panda+Panda | start 0.078 s, 153.5 mm/s, offset 0.144 mm; start 0.078 s, 153.5 mm/s, offset 0.12 mm | start 0.203 s, 92.6 mm/s, offset 0.053 mm; start 0.203 s, 92.6 mm/s, offset 0.15 mm | 0 / 0 |
| TwoArmHandover:Panda+Panda | start 0.078 s, 153.5 mm/s, offset 0.139 mm; start 0.077 s, 153.5 mm/s, offset 0.131 mm | start 0.203 s, 92.6 mm/s, offset 0.073 mm; start 0.203 s, 92.6 mm/s, offset 0.17 mm | 0 / 0 |
| Lift:Sawyer:PandaGripper | start 0.079 s, 153.5 mm/s, offset 0.122 mm | start 0.203 s, 92.6 mm/s, offset 0.098 mm | 0 / 0 |
| Lift:UR5e:PandaGripper | start 0.079 s, 153.5 mm/s, offset 0.115 mm | start 0.203 s, 92.6 mm/s, offset 0.145 mm | 0 / 0 |

| environment without one | state hash as is | with the fix | |
|---|---|---|---|
| Lift:Sawyer | 45caca74945a452f | 45caca74945a452f | identical |
| Lift:UR5e | 948a5fa0938ab9fc | 948a5fa0938ab9fc | identical |
| Lift:Kinova3 | 5085fbde5438af39 | 5085fbde5438af39 | identical |
| Lift:IIWA | ad450c5c90c62552 | ad450c5c90c62552 | identical |
| Lift:Jaco | 75c0a2bb29fdc52d | 75c0a2bb29fdc52d | identical |
| Lift:XArm7 | 97222af13ee54deb | 97222af13ee54deb | identical |
| TwoArmLift:Baxter | dde58063cd208c5d | dde58063cd208c5d | identical |
| Wipe:Panda | b5278599b72a623f | b5278599b72a623f | identical |
| Lift:Tiago | b5781d3460246eec | b5781d3460246eec | identical |
| Lift:SpotWithArmFloating | cab6c441349c61f8 | cab6c441349c61f8 | identical |
| Stack:Panda:RethinkGripper | 8a7260467ff35559 | 8a7260467ff35559 | identical |
| Lift:Panda:Robotiq140Gripper | 3d64accc858ec1a3 | 3d64accc858ec1a3 | identical |
| Lift:Panda:RobotiqThreeFingerGripper | cb89b910a090d684 | cb89b910a090d684 | identical |
| Door:Panda:SuctionGripper | 066101a5c18bbdb2 | 066101a5c18bbdb2 | identical |

The 14 set-ups without a Franka hand are bit-identical. The "as is" and "without" columns were run again and equal those of the first version. "Offset" is half the difference between the two fingers' travel; without the coupling it stays about as it is.

## cost
`python3 pjl/cost.py --out pjl/fixes/pick_place_can-F01/runs/cost2 --fix pjl/fixes/pick_place_can-F01/fix.diff --env ...` (full command: `runs/pass2/cost.sh`; environments timed by `evidence/scripts/cost_env.py`, 200 control steps):

pass: run time +0.2 % (98 % interval -1.1 to +1.5 %, limit 5 %) over 11 environments, 94 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 1.10 | 1.12 | -1.8 % | 763 | 774 |
| Lift:Panda | 3 | 0.40 | 0.40 | -1.0 % | 775 | 780 |
| NutAssemblySquare:Panda | 3 | 0.54 | 0.55 | -0.1 % | 782 | 787 |
| Door:Panda | 3 | 0.39 | 0.39 | -1.1 % | 788 | 779 |
| TwoArmLift:Panda+Panda | 10 | 0.80 | 0.81 | +0.6 % | 1068 | 1070 |
| TwoArmHandover:Panda+Panda | 10 | 0.79 | 0.80 | +1.2 % | 1045 | 1054 |
| Lift:PandaOmron | 3 | 0.55 | 0.56 | +0.7 % | 959 | 989 |
| Lift:Sawyer | 3 | 0.39 | 0.40 | +1.9 % | 957 | 968 |
| Lift:UR5e | 3 | 0.61 | 0.60 | -2.3 % | 737 | 765 |
| TwoArmLift:Baxter | 3 | 0.77 | 0.78 | +0.2 % | 1077 | 1064 |
| Wipe:Panda | 3 | 0.43 | 0.43 | +0.5 % | 736 | 729 |

Open: none. Memory: the medians differ by -13 to +30 MB. This is noise: `Lift:UR5e`, which has no Franka hand, differs by +28 MB; the fix itself stores 100 references to small arrays per Franka hand. For other grippers the code is one append and one pop per physics step.

## correctness
All measured on this version; `bash evidence/scripts/rerun.sh OUT pjl/fixes/pick_place_can-F01 pjl/cases/pick_place_can-R01` repeats the runs of this section, the survey, the ablation and the runs with both fixes.

Key measurement (case's `simfoot.py`, `hold.py`, `measure.py`; `evidence/sim_delay.txt`, `hold.txt`, `measure.txt`), seeds 23, 24, 28:

| quantity | as is | fixed | real hand |
|---|---|---|---|
| start of closing after the command | 0.048-0.063 s | 0.202 s | 0.18-0.25 s (fixed part) |
| closing speed, both fingers together, measured | 124-136 mm/s | 92 mm/s | 92-93 mm/s (maker's limit 100) |
| start of opening from the held can (seeds 23, 24) | 0.347-0.351 s | 0.303-0.306 s | 0.26-0.32 s |
| seed 28: both pads press the can | after 0.264 s | never; hand 40 mm up at 0.5 s | |

Physics: steady speed = (20 N force limit - 1 N dry friction) / 410 N s/m = 46 mm/s per finger, 93 mm/s together; measured 92.
Gain: at 1000 N/m the force falls below its limit in the last 20 mm; opening from the can then runs at 33 mm/s (`ablation.txt`, kp1000_24).

Results (`flip.py`, controls = damping +-5 %; `evidence/flips.md`): demo seeds 20-39: "7 of 20 results change (7 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips". Demo 10-19: "2 of 10 results change (2 success to failure, 0 failure to success); a harmless change flips 0 of 20: unclear" (12, 19). Demo and fresh 0-9: 0 of 20. Over demo 0-59: 14 success to failure, 1 failure to success (seed 52).
The first version changed 9 of 20 in seeds 20-39. The two that now succeed, 35 and 36, are the closest calls: in the case's `rise.txt` the hand rises 31.2 and 31.1 mm there in the time the real hand needs, against a limit of 28.6 mm; the other seven rise 41.7 mm or more. With `plate_push_swap-F01` applied, 35 fails again and 36 does not. So the coupling can decide a close call here, unlike in the case (same 12 of 40 with and without it, on `demo.diff`).

Side effects:
- `PandaGripper.speed` 0.2 -> 0.5. The command is integrated by this amount per control step. After a hold it first has to unwind; added to the delay, opening would start only after 0.52 s (`ablation.txt`, ramp02_24). With 0.5 it is 0.31 s. A single close or open action now moves the target by 10 mm per finger instead of 4 mm; action 0 still holds the target (both from the code: 0.5 or 0.2 of the half range, 20 mm).
- Playback with a recorded model XML (`evidence/scripts/playback.py`, `evidence/playback.txt`): actions of 10 robomimic Can (PH) demonstrations played open loop the way `playback_demonstrations_from_hdf5.py --use-actions` does it. The finger drive then comes from the XML (damping 100, kp 1000), delay and `speed` from the code: closing starts after 0.22-0.23 s (before 0.04-0.08 s) and then runs at 232-263 mm/s (before 111-134 mm/s), because the old drive follows the shorter command ramp. That is neither the old nor the corrected hand. All 10 still succeed. With the code's own model 8 of 10 succeed (environment seed 0; 10 of 10 before). Playback of the recorded states, the script's default, sets each state and does not use the drive (read in the code, not run).
- The held can still floats sideways with the uncoupled fingers: 0.67 and 1.31 mm (seeds 23, 24; as is 1.09 and 5.77 mm). With `plate_push_swap-F01`: 0.00 mm.
- Opening from fully closed or from a thin object starts after 0.20 s, somewhat earlier than the real 0.26-0.32 s; as is, that start was not delayed at all.
- Grip force (`evidence/grip_force.txt`): objects narrower than 40 mm were held with less than the 20 N limit, e.g. 4.9 N at 10 mm width; now 20 N per finger from 10 mm width up (14.1 N at 6 mm). 40 and 50 mm objects: unchanged (19.8-20 N).
- First command after a reset acts at once: no earlier command exists. The alternative, holding the reset target for 0.2 s, would delay every episode's start.
- Seeds 23, 24 (`evidence/side.txt`): peak energies unchanged to 0.01 J, largest contact force unchanged (60.9 N), 0 warnings, bin margin 72 -> 70 and 97 -> 91 mm. Solver warnings: 0 before and after in all environments above. Not checked: policies trained in robosuite.
- `TwoArmHandover(prehensile=False)`, whose start puts the hammer into the hand (Baxter with Franka hands; with two Pandas this option crashes upstream before and after, `robot.controller` no longer exists): dropped in the first second in 1 of 20 seeds, before and after (`evidence/handover.txt`). The extra drop of the first version is gone.
- Recorded demonstrations whose lift is timed to the faster hand can fail when their actions are replayed; this is the finding itself.

## interactions
No earlier approved fixes in `base.diff`. `current.diff` equals `fix.diff`. With `--base current.diff`, seeds 23, 24 and 28 give the same state hashes as `--diff fix.diff` (rows `current_*`).

With `plate_push_swap-F01` (`runs/plate_push_swap-F01.diff`; `evidence/with_plate_push_swap.txt`):
- `git apply --index` on the pinned commit: clean in both orders, same resulting tree (`evidence/diffs/both.diff`).
- Key measurement, seeds 23, 24, 28 (rows `both_*` of `sim_delay.txt`, `hold.txt`):

| quantity | as is | this fix | both |
|---|---|---|---|
| start of closing | 0.048-0.063 s | 0.202 s | 0.202 s |
| closing speed | 124-136 mm/s | 92 mm/s | 91-92 mm/s |
| start of opening from the held can (23, 24) | 0.347-0.351 s | 0.303-0.306 s | 0.303-0.305 s |
| sideways float of the held can (23, 24) | 1.09, 5.77 mm | 0.67, 1.31 mm | 0.00, 0.00 mm |
| demo 0-59, results changed against as is | | 14 to failure, 1 to success | 15 to failure (the same 14 and seed 35), 1 to success |

- One thing must change when both are in: that fix's own test `test_coupled_fingers[PandaGripper-25]` fails with both applied (finger travel 1.2 mm, it asks for more than 10). It pushes one finger with 25 N, which only moves the old, soft drive; the coupled motors now hold with 2 x 20 N. With 60 N it passes with both and with that fix alone, and still fails without the coupling, with and without this fix; 50 N does too, with less margin (2 x (20 + 1) N to overcome). Whichever pull request is merged second needs `("PandaGripper", 60)` there. I did not touch that fix. This fix's own test passes with both.

## video
`evidence/key.mp4` (as is | fixed, seed 28, side camera, 3.6-5.0 s, 4x slower: same as the case):
`$VIDEO pjl/fixes/pick_place_can-F01/runs/pass2/key/as_is_28 pjl/fixes/pick_place_can-F01/runs/pass2/key/fixed_28 --out pjl/fixes/pick_place_can-F01/evidence/key.mp4 --cam side --t0 3.6 --t1 5.0 --slow 4 --labels "as is" "fixed"`
Made again with this version.

## balance
Each part and its measured need (seeds 24, 28; `evidence/ablation.txt`):
- `delay` property + queue in the controller | without the delay (`diffs/no_delay.diff`) 1 of 20 results changes (seed 27) instead of 7, demo 20-39. No flag; 0 s runs through the same code.
- damping | sets the measured speed.
- gain | without it the last 20 mm slow down (33 mm/s when opening from the can).
- `speed` 0.5 | without it opening starts at 0.52 s. Its price is the fast closing with an old recorded XML (see correctness).
Traded: one delay for both directions instead of separate values, and no values for other grippers.

## pr_text
Give the Panda gripper the start delay and speed of the real Franka Hand

The simulated Franka Hand closes sooner and faster than the real one, so a policy or demonstration can lift about 0.3 s after the close command and still hold the object. On a real Panda the fingers have not reached it by then.

| measured in `PickPlaceCan` episodes, 20 Hz | before | after | real hands |
|---|---|---|---|
| start of closing after the command | 0.05-0.06 s | 0.20 s | 0.18-0.25 s |
| closing speed, both fingers together | 124-136 mm/s | 92 mm/s | 92-93 mm/s |
| start of opening from a held can | 0.35 s | 0.30-0.31 s | 0.26-0.32 s |

The real values are measured from logged commands and finger widths of Panda arms in four public datasets (`austin_buds`, `austin_sailor`, `austin_sirius`, `utaustin_mutex`; about 4,300 closings). The closing delay is the fixed part, after separating the time a command waits for the previous one; that split relies on the published version of the lab's control program. Franka's [manual](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf) gives a maximum of 50 mm/s per finger. One [paper](https://arxiv.org/abs/2602.10013) reports a shorter delay, 70-100 ms, on the newer Franka Research 3.

**Changes**
- `GripperModel.delay`: time in seconds between a command and its effect, 0 by default. `SimpleGripController` applies it at the physics rate, so it does not depend on `control_freq`. Pending commands are dropped at a reset, and the first command after a reset acts at once.
- `PandaGripper`: `delay` is 0.2 s. `speed` goes from 0.2 to 0.5 per control step; otherwise unwinding the integrated command after a grasp would add 0.3 s to the opening.
- `panda_gripper.xml`: finger damping 100 -> 410 and `kp` 1000 -> 10000, with the same 20 N force limit.
- New test `test_panda_gripper_timing`.

MuJoCo's own actuator `delay` gives the same timing, but it needs MuJoCo 3.5 (robosuite supports 3.3), and its history starts at zero after a reset, which closes this hand for the first 0.2 s.

**What changes for users**
- Everything that uses the Panda gripper behaves differently. Replaying 60 robomimic Can (PH) demonstrations with a tracking controller, 59 succeeded before and 46 do now (14 newly fail, 1 newly succeeds): the recorded lifts are timed to the faster hand. Policies trained with the faster gripper may need new data.
- Playing back the actions of a demonstration that loads its own recorded model XML mixes old and new: the finger drive comes from that XML, the delay and `speed` from the code. In 10 robomimic Can demonstrations the fingers then started after 0.22-0.23 s and closed at 230-260 mm/s (before: 0.04-0.08 s and 110-135 mm/s). All 10 still succeeded, but the motion is no longer the recorded one. To reproduce it, use the robosuite version from before this change.
- Objects narrower than 40 mm are now held with up to the full 20 N per finger. Before, the force fell with the width (5 N at 10 mm).
- All other grippers are unchanged: 14 robot, gripper and environment combinations without the Panda gripper give bit-identical states.
- Run time: +0.2 % over 11 environments (98 % interval -1.1 to +1.5 %).

**Tests**
The existing tests give the same results before and after. I ran them in small groups because of limited memory; `test_all_environments` with `TwoArmTransport` and two Sawyers did not fit into memory on either version and was not run to the end. `black` and `isort` are clean.

**Other pull requests**
- The real hand's two fingers are also coupled (one motor drives both). That is a separate pull request, #892, which couples the fingers of several grippers. The two apply cleanly in either order, and the timing above is the same with both. Its test pushes one finger with 25 N, which hardly moves the stiffer drive; whichever is merged second should raise that to 60 N.
- #855, #868 and #888 apply cleanly with this one. #878 conflicts in the lines next to the finger joints; keeping both sides resolves it, and the timing stays the same.

## review_answers
1 | Joint equality removed from `panda_gripper.xml`; the test's mirror check and its docstring, `fix.md` and the PR text (title included) no longer contain it; the docs line is about `delay` only and stays. P3 is stated as carried by `plate_push_swap-F01`. Delay, damping, gain and `speed` are unchanged. | `fix.diff`; `## case`; `## pr_text`
2 | Measured again on the new `fix.diff`: key measurement, other metrics, flips (now 7 of 20 instead of 9, explained), the 11 environments with and 14 without the hand, ablations, grip force, handover, reset, tests, cost, video, open PRs. Kept from the first version because they cannot depend on the coupling: the per-environment test results of the pinned commit ("before"), the 3 PRs' conflicts among themselves, the search of issues, that MuJoCo 3.3.1 rejects `delay` (run again anyway), and all real-hand values. | `evidence/*`; `evidence/scripts/rerun.sh`; `## correctness`, `## generality`, `## tests`, `## cost`
3 | Applies cleanly in both orders with the same tree; key measurement and 60 seeds with both applied. Found: that fix's own test needs a stronger push (60 N instead of 25 N) once both are in; not changed by me, because it belongs to the other fix. | `evidence/with_plate_push_swap.txt`; `evidence/diffs/both.diff`; `## interactions`
4 | Run, not only read: 10 demonstrations played back with their recorded XML. It is more than "old drive, new delay": `speed` also comes from the code, so the fingers close at 230-260 mm/s there. Sentence added; the coupling is named as a separate pull request without a number; speeds given as measured (124-136 and 92 mm/s). | `evidence/playback.txt`, `evidence/scripts/playback.py`; `## pr_text`
5 | Commit amended: author and committer `Nevo Biton <46481952+nevobiton8@users.noreply.github.com>`, no `Co-Authored-By`; no "Generated with" line in the commit or the PR text. | `git -C pjl/fixes/runs/upstream log -1 --format=fuller pjl/pick_place_can-F01`
