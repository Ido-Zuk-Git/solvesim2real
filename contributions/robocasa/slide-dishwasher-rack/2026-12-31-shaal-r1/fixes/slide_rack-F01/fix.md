# Fix slide_rack-F01

## case
slide_rack-R01. Parts: none beyond the case itself (the arm works on past its joint limit, where the real arm aborts).
BASE yes: the demo's rule is kept (at the first crossing of a joint limit the arm drops the controller's torques and holds the angles it had, within the motor limits, until reset). Changed: the stop also ends when a simulation state is set; which arms (a property of the robot model instead of a class-name test), where (one place, the composite controller, instead of a call in each robot class), and a warning that says what happened. On the scene the fix gives the demo's states bit for bit (`## correctness`).
Corrections to the page: none; `ruling.md` `## explanation_check` lists no `minor:` line.

## level
Cause: nothing between the arm controller's torque and the motor compares the measured joint angles with the limits. On the real arm its control box does this, below any user controller.
- engine | a MuJoCo joint limit that stops the motors | not chosen: the limit is documented as a one-sided constraint (https://mujoco.readthedocs.io/en/3.3.1/modeling.html, "Solver parameters"), intended behaviour; an engine does not know which robot has a fault stop.
- simulator core | `CompositeController.run_controller`, the only function through which every robot class (fixed, wheeled, legged) and every arm controller (OSC, IK, joint position / velocity / torque, whole-body IK) sends its arm torques | chosen: it is the simulated counterpart of the control box. The object is made anew at every reset, so the stop is cleared there without extra code. Setting a state without a reset keeps the object, so that case has its own check (`## correctness`).
- simulator core, in the robot classes (the demo's place) | the same call in `FixedBaseRobot.control`, `WheeledRobot.control` and `LeggedRobot.control`, plus a reset line | works, but three copies of one rule.
- model defaults | another joint range or a stiffer limit in `panda/robot.xml` | refuted by the case: the range is already Franka's, and with the stop moved out the arm leans on the next one (`evidence/variants.md`, stop_moved_out: 0 of 8 results change).
- a controller that stays away from the limits (a joint wall) | not chosen: it is another controller, not the robot's reaction. robosuite's controllers stand for the user's own, and a user who adds a wall never meets the stop (case `variants.md`, wall: 8 of 8 succeed).
- special case | per task, as Wipe does with `check_q_limits` | not chosen: every task would need it.
The behaviour is not the same for all arms, so it follows the parameter rule: on by itself for the arms whose real counterpart stops, off for the others. No user setting.

## patch
Branch `pjl/slide_rack-F01` in `pjl/fixes/runs/upstream`, commit f60666a56864828600312bdd521cc6f20ab80b5f, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (still the upstream head). Author: the git identity of this machine.
```diff
diff --git a/robosuite/controllers/composite/composite_controller.py b/robosuite/controllers/composite/composite_controller.py
index 423f368c..4b59ad4b 100644
--- a/robosuite/controllers/composite/composite_controller.py
+++ b/robosuite/controllers/composite/composite_controller.py
@@ -50,6 +50,12 @@ class CompositeController:
 
         self._applied_action_dict = {}
 
+        # For arms that stop when they pass a joint limit: the limits, the joint positions at which an arm stopped, and
+        # those it had in the last simulation step
+        self._joint_limits = {}
+        self.stopped_qpos = {}
+        self._last_qpos = {}
+
     def load_controller_config(
         self, part_controller_config, composite_controller_specific_config: Optional[Dict] = None
     ):
@@ -69,6 +75,10 @@ class CompositeController:
         self._validate_composite_controller_specific_config()
         self.setup_action_split_idx()
 
+        if self.robot_model.stops_at_joint_limits:
+            for arm in self.arms:
+                self._joint_limits[arm] = self.sim.model.jnt_range[self.part_controllers[arm].joint_index].tolist()
+
     def _init_controllers(self):
         for part_name in self.part_controller_config.keys():
             controller_params = self.part_controller_config[part_name]
@@ -111,10 +121,48 @@ class CompositeController:
         self._applied_action_dict.clear()
         for part_name, controller in self.part_controllers.items():
             if enabled_parts.get(part_name, False):
-                self._applied_action_dict[part_name] = controller.run_controller()
+                torques = self._stop_at_joint_limits(part_name, controller) if part_name in self._joint_limits else None
+                self._applied_action_dict[part_name] = controller.run_controller() if torques is None else torques
 
         return self._applied_action_dict
 
+    def _stop_at_joint_limits(self, arm, controller):
+        """
+        Once a joint of @arm has passed its position limit, the arm is held where it was at that moment, and
+        @controller does not run. Lasts until the controllers are loaded again (i.e.: until the next reset), or
+        until a simulation state is set (e.g.: with sim.set_state).
+
+        Args:
+            arm (str): Name of the arm
+            controller (Controller): Controller of this arm
+
+        Returns:
+            None or np.array: Torques that hold the arm, None if it is not stopped
+        """
+        controller.update()
+        if arm in self.stopped_qpos:
+            # joints that are not where their velocities take them in one step were moved by setting a state
+            dt = controller.model_timestep
+            joints = zip(controller.joint_pos.tolist(), self._last_qpos[arm], controller.joint_vel.tolist())
+            if any(abs(pos - last - dt * vel) > 1e-4 for pos, last, vel in joints):
+                del self.stopped_qpos[arm]
+        if arm not in self.stopped_qpos:
+            # runs at every simulation step: for a few joints, floats are about 3 times faster than numpy here
+            joints = zip(controller.joint_names, controller.joint_pos.tolist(), self._joint_limits[arm])
+            passed = [name for name, pos, (low, high) in joints if pos < low or pos > high]
+            if not passed:
+                return None
+            self.stopped_qpos[arm] = controller.joint_pos
+            ROBOSUITE_DEFAULT_LOGGER.warning(
+                f"{passed[0]} passed its position limit: "
+                f"like the real robot, the {arm} arm stops and ignores actions until a reset or until a state is set."
+            )
+        self._last_qpos[arm] = controller.joint_pos.tolist()
+        # critically damped, 50 rad/s
+        acc = 2500.0 * (self.stopped_qpos[arm] - controller.joint_pos) - 100.0 * controller.joint_vel
+        controller.new_update = True  # as at the end of run_controller
+        return controller.mass_matrix @ acc + controller.torque_compensation
+
     def get_control_dim(self, part_name):
         if part_name not in self.part_controllers:
             return 0
diff --git a/robosuite/models/robots/manipulators/iiwa_robot.py b/robosuite/models/robots/manipulators/iiwa_robot.py
index 68b7326c..74589fa5 100644
--- a/robosuite/models/robots/manipulators/iiwa_robot.py
+++ b/robosuite/models/robots/manipulators/iiwa_robot.py
@@ -49,6 +49,11 @@ class IIWA(ManipulatorModel):
     def _horizontal_radius(self):
         return 0.5
 
+    @property
+    def stops_at_joint_limits(self):
+        # https://github.com/machines-in-motion/machines-in-motion.github.io/wiki/Troubleshooting
+        return True
+
     @property
     def arm_type(self):
         return "single"
diff --git a/robosuite/models/robots/manipulators/manipulator_model.py b/robosuite/models/robots/manipulators/manipulator_model.py
index 07946abc..d8a940e7 100644
--- a/robosuite/models/robots/manipulators/manipulator_model.py
+++ b/robosuite/models/robots/manipulators/manipulator_model.py
@@ -220,6 +220,17 @@ class ManipulatorModel(RobotModel):
         """
         return {}
 
+    @property
+    def stops_at_joint_limits(self) -> bool:
+        """
+        Whether the real arm stops with an error, until a user clears it, when a joint passes its position limit. Only
+        set this for arms that are known to do so and whose joint ranges in the xml are the limits of the real arm.
+
+        Returns:
+            bool: (Default is False)
+        """
+        return False
+
     @property
     def arm_type(self) -> str:
         """
diff --git a/robosuite/models/robots/manipulators/panda_robot.py b/robosuite/models/robots/manipulators/panda_robot.py
index 413697e2..10989f5c 100644
--- a/robosuite/models/robots/manipulators/panda_robot.py
+++ b/robosuite/models/robots/manipulators/panda_robot.py
@@ -52,6 +52,11 @@ class Panda(ManipulatorModel):
     def _horizontal_radius(self):
         return 0.5
 
+    @property
+    def stops_at_joint_limits(self):
+        # https://frankarobotics.github.io/docs/robot_specifications.html
+        return True
+
     @property
     def arm_type(self):
         return "single"
diff --git a/robosuite/models/robots/manipulators/xarm7_robot.py b/robosuite/models/robots/manipulators/xarm7_robot.py
index 6e8fdf6b..38adff15 100644
--- a/robosuite/models/robots/manipulators/xarm7_robot.py
+++ b/robosuite/models/robots/manipulators/xarm7_robot.py
@@ -52,6 +52,11 @@ class XArm7(ManipulatorModel):
     def _horizontal_radius(self):
         return 0.5
 
+    @property
+    def stops_at_joint_limits(self):
+        # https://docs.ufactory.cc/user_manual/ufactoryStudio/12.error_handling.html (C23)
+        return True
+
     @property
     def arm_type(self):
         return "single"
diff --git a/tests/test_robots/test_joint_limit_stop.py b/tests/test_robots/test_joint_limit_stop.py
new file mode 100644
index 00000000..f41bb441
--- /dev/null
+++ b/tests/test_robots/test_joint_limit_stop.py
@@ -0,0 +1,63 @@
+"""
+Tests that arms which stop at their joint limits on the real robot also do so in simulation.
+
+$ pytest -s tests/test_robots/test_joint_limit_stop.py
+"""
+import numpy as np
+import pytest
+
+import robosuite as suite
+from robosuite.controllers import load_composite_controller_config
+
+
+def _arm_motion(env, steps=5):
+    """Largest joint motion (rad) in @steps equal actions, and the arms that are stopped after them."""
+    robot = env.robots[0]
+    qpos_index = robot.part_controllers["right"].qpos_index
+    start = np.array(env.sim.data.qpos[qpos_index])
+    action = np.zeros(env.action_dim)
+    action[:3] = [-1.0, 1.0, 1.0]
+    motion = 0.0
+    for _ in range(steps):
+        env.step(action.copy())
+        motion = max(motion, np.abs(env.sim.data.qpos[qpos_index] - start).max())
+    return motion, robot.composite_controller.stopped_qpos
+
+
+@pytest.mark.parametrize(
+    "robot, stops", [("Panda", True), ("PandaOmron", True), ("XArm7", True), ("IIWA", True), ("Sawyer", False)]
+)
+def test_joint_limit_stop(robot, stops):
+    env = suite.make(
+        "Lift",
+        robots=robot,
+        controller_configs=load_composite_controller_config(controller="BASIC"),
+        has_renderer=False,
+        has_offscreen_renderer=False,
+        use_camera_obs=False,
+        ignore_done=True,
+        seed=0,
+    )
+    env.reset()
+    state = env.sim.get_state()
+
+    # the last joint starts just past its limit
+    controller = env.robots[0].part_controllers["right"]
+    env.sim.data.qpos[controller.qpos_index[-1]] = env.sim.model.jnt_range[controller.joint_index[-1], 1] + 0.001
+    env.sim.forward()
+    motion, stopped = _arm_motion(env)
+    assert ("right" in stopped) == stops
+    assert (motion < 0.01) == stops
+
+    # setting a state clears the stop, and so does a reset
+    env.sim.set_state(state)
+    env.sim.forward()
+    motion, stopped = _arm_motion(env)
+    assert not stopped
+    assert motion > 0.02
+
+    env.reset()
+    motion, stopped = _arm_motion(env)
+    assert not stopped
+    assert motion > 0.02
+    env.close()
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`python3 sim/tools/run.py --upstream`: moved false; fetched again into the clone).
Issues and pull requests: GitHub search "joint limit" in the repository, and the titles of all 94 open pull requests: none adds a stop at a joint limit. Closed issue https://github.com/ARISE-Initiative/robosuite/issues/810 is about the Jaco's initial pose.
All open pull requests were fetched and compared with the files of this fix (775 shares no history with master and was not compared):
- open PR https://github.com/ARISE-Initiative/robosuite/pull/860 | composite_controller.py (whole-body IK options) | merges cleanly | our new test and its `test_whole_body_ik_config.py` on the merged code: 9 passed
- open PR https://github.com/ARISE-Initiative/robosuite/pull/741 | composite_controller.py | conflicts with this fix and with master alike: 1 conflict hunk in this file with and without the fix, so the fix adds none | not run (no merged code); named in `## pr_text`
- open PR https://github.com/ARISE-Initiative/robosuite/pull/589 | composite_controller.py | conflicts with this fix and with master alike: 4 conflict hunks in this file with and without the fix, so the fix adds none | not run (no merged code); named in `## pr_text`
- open PR https://github.com/ARISE-Initiative/robosuite/pull/584 | composite_controller.py | conflicts with this fix and with master alike: 2 conflict hunks in this file with and without the fix, so the fix adds none | not run (no merged code); named in `## pr_text`
Two that share no file but touch the same behaviour:
- open PR https://github.com/ARISE-Initiative/robosuite/pull/878 | none (Panda inertias; the hold uses the mass matrix) | merges cleanly | the new tests of both: 6 passed
- open PR https://github.com/ARISE-Initiative/robosuite/pull/868 | none (`reset_controllers()` after restoring a state; it loads the controllers again, which also clears a stop; this fix does not need it) | merges cleanly | our new test and its `test_action_playback.py`: 10 passed

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/slide_rack-F01 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY --jobs 4`
Before: 256 passed, 61 skipped, 5 failed. After: 261 passed, 61 skipped, 5 failed. Changed: only the 5 new tests (absent -> passed).
The 5 failures are the same on both versions and come from this machine: one needs the optional `mink` package (GR1FixedLowerBody), four need an EGL device that the default choice does not give here (`test_all_environments`, `test_camera_transforms`, `test_environment_determinism`, `test_offscreen_renderer`). With `MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=1` (software rendering) these four pass on both versions (`runs/r_base_*.log`, `runs/ret2/egl_*.log`; run with pytest directly, one file each).
New: `tests/test_robots/test_joint_limit_stop.py`, 5 cases. Panda, PandaOmron, XArm7 and IIWA stop (under 0.01 rad of motion in 5 control steps of a constant command), and move again after a saved state is set back and after a reset; Sawyer does not stop.
Style: black 22.10.0 and isort 5.13.2 (the versions of `.pre-commit-config.yaml`), no change needed in the files of the fix.

## generality
The condition: the robot model says that the real arm stops (`stops_at_joint_limits`), and a joint of the arm is outside its range now. Sources read (copies in `runs/sources/`):

| arm | stops | why |
|---|---|---|
| Panda, and PandaOmron, PandaDexRH, PandaDexLH by inheritance | yes | the case's S1 and S2; the xml ranges are Franka's FER ranges |
| XArm7 | yes | https://docs.ufactory.cc/user_manual/ufactoryStudio/12.error_handling.html : C23 "Joints Angle Exceed Limit"; after an error "the robotic arm will stop working immediately" and "Users need to clear these errors manually". The xml ranges equal those of the maker's SDK (https://raw.githubusercontent.com/xArm-Developer/xArm-Python-SDK/master/xarm/core/config/x_config.py, XARM7_X4) |
| IIWA | yes, weaker source | a laboratory's notes on its real arm, not KUKA's manual, which was not found: https://github.com/machines-in-motion/machines-in-motion.github.io/wiki/Troubleshooting , "Joint limits exceeded": a click, red lights, "hardware limit exceeded" in the logs, and the joint must be moved back by hand in T1 mode. The xml ranges (170, 120, 170, 120, 170, 120, 175 degrees) equal those in https://raw.githubusercontent.com/IFL-CAMP/iiwa_stack/master/iiwa_description/urdf/iiwa7.xacro |
| UR5e | no | the real arm does stop (C191A1 "Joint position limit violated", https://www.universal-robots.com/manuals/EN/HTML/SW5_23/Content/prod-err-codes/topics/CODE_191.html ), but the xml's elbow range of 180 degrees is not its limit: Universal Robots' own description calls it "artificially" half the real one (https://raw.githubusercontent.com/UniversalRobots/Universal_Robots_ROS2_Description/humble/config/ur5e/joint_limits.yaml ). A stop there would be wrong. It would need the right range first |
| Kinova3 | no | the user guide (https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf , tables 39 and 70-72, "Behavior at joint limits") says the joint stops at the limit without an error, lists no joint-limit threshold among the safety errors, and gives 128.9, 147.8 and 120.3 degrees where the xml has 138, 152 and 128 |
| Sawyer, Baxter, Jaco, Tiago, GR1, Spot | no | no source found that says they stop; left as they are |

Survey: `pjl/fixes/slide_rack-F01/survey.sh $PY OUT EXPORT_AS_IS EXPORT_FIX` (robosuite's own environments, 5 s each, large held or random actions, both versions; `evidence/survey.md`): 35 cases, 0 against expectation.
- All 7 single-arm environments with a Panda, held and random actions (14 cases): a joint passes its limit in every one, and the arm then stops. As is it moved on by 0.8 to 5.2 rad.
- The Panda variants, XArm7, IIWA, three two-arm environments, IK_POSE, and `lite_physics=False`: the same.
- Before the first crossing the states are bit-identical in every case. Kinova3, Jaco, Baxter, Tiago and SpotWithArm pass a limit too, and their whole runs are bit-identical, as are Sawyer and UR5e, which never pass one.
- OSC_POSITION, JOINT_POSITION, JOINT_TORQUE and whole-body IK (PandaOmron) never passed a limit in these runs: bit-identical, so the stop itself was not seen with them. The Reviewer's cases (`runs/review/mysurvey2.py`) do take JOINT_POSITION, JOINT_TORQUE and whole-body IK past a limit, and RoboCasa's TurnOnStove. Run again on this version, they give the same results file as the Reviewer's run of the first version, state hashes included (`runs/ret2/my2_*_fix.json`): leaving out the controller of a stopped arm changes no state there either.
- Not run: GR1 (needs the optional `mink` package, not installed) and JOINT_VELOCITY, which fails on both versions with an upstream error (`torque_compensation` has no setter; open pull requests 794 and 795).

## cost
`pjl/fixes/slide_rack-F01/cost.sh OUT $PY EXPORT_AS_IS EXPORT_FIX pjl/cases/slide_rack-R01 pjl/fixes/slide_rack-F01/fix.diff` (it calls `pjl/cost.py` with the scene, its variant and five of robosuite's environments through `timing.py`; 15000 physics steps each):
pass: run time -0.1 % (98 % interval -2.4 to +1.6 %, limit 5 %) over 7 environments, 56 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 12.54 | 12.48 | -2.0 % | 1344 | 1344 |
| target | 3 | 11.02 | 10.61 | -2.4 % | 1238 | 1237 |
| Lift Panda stops | 3 | 4.31 | 3.29 | -25.5 % | 857 | 857 |
| Lift Panda inside | 10 | 4.26 | 4.32 | +1.4 % | 857 | 857 |
| Lift Sawyer | 3 | 4.40 | 4.52 | +1.6 % | 1082 | 1082 |
| NutAssembly Panda inside | 3 | 5.11 | 5.13 | +0.1 % | 848 | 848 |
| TwoArmLift 2 Panda inside | 3 | 8.26 | 8.41 | +2.1 % | 1160 | 1160 |

- Where no joint passes a limit (Lift, NutAssembly, TwoArmLift "inside"; Sawyer has no check at all): the cost is the comparison of 7 joint angles with their range at each physics step. Measured inside one process with the check on and off in turn (`insitu.py`, `evidence/insitu.txt`): 5.5 us of 289 us (1.9 %) for one Panda, 8.1 us of 544 us (1.5 %) for two.
- Where the arm stops: "Lift Panda stops" gets 25.5 % faster, the scene and `target` by 2.0 and 2.4 % (3 pairs each), because the controller of a stopped arm does not run; only the hold torque and the check for a set state (`## correctness`) are computed. This is less work after a stop, not a faster simulator, so the total over all environments says little about the check. The rows "inside" show that.
- As small as it can be: earlier versions were measured and replaced. All give the same states in the scene.
  - numpy, ranges read at each step: +3.1 % overall (interval +0.4 to +4.7 %), `runs/cost_first`; numpy, stored ranges: +3.8 % (+0.5 to +5.0 %), 14.5 us per step in place, `runs/cost2`; Python floats: +1.5 % (-1.2 to +2.5 %), "Lift Panda stops" +3.9 %, `runs/cost3`. The Reviewer saw the last one.
  - The same with the check for a set state: +0.6 % (-1.2 to +3.0 %), but "Lift Panda stops" +5.4 % and open (`runs/ret/cost`). The controller's torques were still computed after a stop and then thrown away; the version here does not compute them.
- Peak memory: within 1 MB in every environment.

## correctness
Key measurement (`limit.py` of the case; `evidence/limit_fix.json`), seed 7:
| | as is | fixed |
|---|---|---|
| joint 2 passes -1.7628 rad at | 7.502 s, rack 206 mm out | 7.502 s, rack 206 mm out |
| rack at the end (success: at most 15.9 mm) | 0 mm, success | 204 mm, failure |
| largest motion of an arm joint after that | 0.973 rad | 0.0117 rad |
| time the motor pushes into the limit | 5.0 s | 0 s |
| largest torque of the limit on joint 2 | 84 Nm | 1.9 Nm |

The joint stays 1.7 mrad or less past its limit for the rest of the fixed run (5.45 s): the arm is held where it was at the crossing, as intended.
Same states as the accepted demo: seed 7 bf702326fd6e763e for both, and all 45 seeds of the flip runs have equal state hashes (`evidence/hashes.md`, `hashes.py`). The case's and the Judge's results with the demo therefore hold for the fix. Seed 28 of the scene never reaches the limit and equals the as-is run.
Flip count on the seeds of the case and of the Judge (`evidence/flips.md`, `pjl/flip.py --push demo=... --push fix=...`): 38 of 45 results change, all success to failure, on the same seeds for the demo and the fix. These are the 20 seeds of the case (16 change), the 20 of the Judge (17 change) and 5 more of the second third (33, 36, 37, 40, 42: 5 change). The as-is and most demo runs came from earlier tests; the 45 runs of the fix are new. No harmless change was run again: those counts are the case's and the Judge's (1 of 40 each).
The hold: torque = M (2500 (q_stop - q) - 100 qd) + gravity and velocity terms, critically damped (100 = 2 sqrt(2500)), then clipped to the motor limits as every arm torque is.
Side effects, checked on the survey's logs (`runs/ret2/survey/`):
- Braking distance. After a fast crossing (up to 8 rad/s, from full-scale random actions, above Franka's joint speed limits of 2.175 and 2.61 rad/s, the case's S1) the arm overshoots by up to 0.25 rad with a fixed base and 0.75 rad on the Omron base, because its motors saturate; it then returns to the angles of the crossing. A real arm would stay where its brakes stopped it. In the scene, where the arm creeps over the limit, it moves by 0.0117 rad.
- A stopped arm still gives way when something pushes harder than its motors: XArm7 moved 0.115 rad when its opening gripper pushed on the table and two motors were at their 80 Nm. Real brakes would hold more.
- Only the arm stops. Gripper, mobile base, torso and the second arm of another robot go on: they are separate devices.
- MuJoCo solver warnings: none, before or after, in all 35 cases.
- Reset clears the stop (new test), and so does setting a state without a reset (new test). The first version of this fix did not do the latter: an arm whose saved state was set back after a stop drove by itself to the old stop pose (Panda 1.51 and 2.54 rad at up to 9.33 rad/s, PandaOmron 1.04 and 2.91 rad at up to 9.35 rad/s; `runs/review/restore_fix.txt`).
  While an arm is stopped, each physics step now compares its joint angles with the last ones plus velocity times time step. MuJoCo moves a joint by exactly that, so a larger difference (1e-4 rad) means that a state was set: the stop ends and the limits are checked anew on the new state.
  Measured with the Reviewer's script (`runs/review/restore.py`) on this version: the same motion as without the fix in all four cases (Panda 0.0000 rad, PandaOmron 0.1846 and 0.1868 rad).
  `restore.py` (`evidence/restore.md`; `PYTHONPATH=EXPORT $PY pjl/fixes/slide_rack-F01/restore.py OUT.json` on each export, then `restore_table.py`) does the same for the Panda, PandaOmron, XArm7 and IIWA and for `lite_physics=False`, two seeds each, with five ways of setting a state: `set_state_from_flattened`, `set_state`, a state with the same simulation time, only the arm's joint positions written, and a state saved after the crossing. With the first four the arm is free again and moves as it does as is (within 0.001 rad). With the fifth it stops again at once, as it should (at most 0.0033 rad). An undisturbed stop never ended by itself. One of the eight arm and seed pairs without an option (XArm7, seed 4) passes no limit and so tests nothing.
  The 1e-4 rad: an undisturbed step differs by at most 2.3e-16 rad. In the scene (seed 7) the last control step before the crossing is already 1.1e-3 rad from the held pose, so setting back even that state is seen (`runs/ret/before.py`).
  Limits of this check. With MuJoCo's RK4 integrator, which robosuite does not use, a step differs by up to 1.9e-4 rad while the arm brakes, and in one of two runs the stop was taken anew during braking, at a slightly different pose; the arm still stopped. A state holds no record of an earlier stop, so one saved after a stop with all joints inside their limits leaves the arm free.
- Recovery during an episode is not modelled: a user has to clear the error on the real arm.
- Consequence for users: 72 of the 75 published demonstrations of this task pass the limit (case, `demos.json`), so replaying their actions now ends in a stop. That is the finding itself, and the pull request says so.

## interactions
No fix was approved before this one, so there is no other key measurement. `current.diff` equals `fix.diff`. With `--base pjl/fixes/slide_rack-F01/current.diff`, seed 7: state hash bf702326fd6e763e, equal to the run with the case's base and `fix.diff`; the correction shows (failure, rack 204 mm out).

## video
`evidence/key.mp4`: `$VIDEO pjl/cases/slide_rack-R01/runs/as_is pjl/fixes/slide_rack-F01/runs/ret2/fixed --out pjl/fixes/slide_rack-F01/evidence/key.mp4 --cam side --t0 6.5 --t1 10.5 --slow 2 --labels "as is" "fixed"` (camera, seed and window of the case's). The fixed run: `$RUN --seed 7 --out pjl/fixes/slide_rack-F01/runs/ret2/fixed --base pjl/cases/slide_rack-R01/base.diff --diff pjl/fixes/slide_rack-F01/fix.diff`.

## balance
One method, one property, and one line per arm. No option or margin on the limits.
- The property is needed: without it the UR5e would stop at a limit it does not have, and Kinova3, Jaco, Baxter, Tiago and Spot, which pass limits in the survey, would stop without a source for it.
- The check for a set state is needed: without it a restored arm moves by itself by up to 2.9 rad (`## correctness`). It looks at the joint angles because that covers every way of setting a state. Clearing the stop in `MjSim.set_state` would miss `robot.set_robot_joint_positions` and direct writes to `qpos`; comparing the simulation time would miss a state saved at the same time in another rollout. Its 1e-4 rad is not a tuning value: it lies between the rounding of an undisturbed step (at most 2.3e-16 rad) and the change that setting a state makes.
- The warning is needed so that a run that suddenly ignores its actions explains itself. `stopped_qpos` holds the state and lets a task or wrapper read it; no new observation or `done` signal was added.
- The comparison is written with Python floats instead of numpy because it runs at every physics step: about a third of the time (`## cost`).
- While an arm is stopped its controller does not run. Its torques would be thrown away, and leaving them out takes the cost after a stop from +5.4 % to below zero (`## cost`).
- Traded away: a brake model (see the braking distance above), and recovery within an episode.

## pr_text
Stop the Panda, xArm7 and iiwa arms when they pass a joint limit, as the real arms do

**Problem**

In robosuite an arm can lean on its joint limit and keep working: the limit is only MuJoCo's constraint, and nothing compares the joint angles with it. The real Franka arm stops there. Franka lists the joint range among the conditions whose violation "results in an immediate motion abort" ([specifications](https://frankarobotics.github.io/docs/robot_specifications.html)), and libfranka has an error for it ("True if the robot moved past the joint limits").

This changes results. In RoboCasa's `SlideDishwasherRack`, replaying the path of a published human demonstration, joint 2 of the Panda passes its limit with the rack 206 mm from its end, and the arm then pushes the rack all the way in while the limit holds it with up to 84 Nm.

**Change**

- `CompositeController.run_controller` checks the arm joints. Once one is past its range, the arm holds the position it had, within its motor limits, and ignores actions until the next reset, or until a simulation state is set (`sim.set_state`, or joint positions written directly). A warning says so.
- A new robot model property, `stops_at_joint_limits` (default `False`), selects the arms. It is `True` for the Panda and its variants, the xArm7 ([error C23](https://docs.ufactory.cc/user_manual/ufactoryStudio/12.error_handling.html)) and the iiwa ([a lab's notes on its real arm](https://github.com/machines-in-motion/machines-in-motion.github.io/wiki/Troubleshooting); I did not find this in a KUKA manual).
- Other arms are unchanged. The UR5e also stops in reality, but its elbow range in the xml is half the real one, so it is left out here.

**Effect**

- Task results, same controller and seeds with and without the stop: 16 of 20 change on one set of seeds and 17 of 20 on a second, unused set, all from success to failure. Changing the range of joint 2 by 5 % instead changes 1 of 40 in each set.
- With #878 (Panda inertias) applied, fewer change: 5 of 10 and 8 of 20, again all from success to failure; the 5 % change gives 1 of 20 and 0 of 40.
- Until a joint passes its limit, and always for the other arms, trajectories are bit-identical (35 combinations of environment, robot and controller).
- Run time: -0.1 % over seven environments (98 % interval -2.4 to +1.6 %). The check takes about 5 us (under 2 %) per arm and physics step; a stopped arm is cheaper, since its controller does not run. Peak memory is unchanged.

**Please note**

- Recorded actions that drive an arm past its limit no longer replay to the end. In the RoboCasa task above that is 72 of 75 published demonstrations. Replaying recorded *states* still works, and a planner or sampler that sets a saved state back after a stop needs no reset: the arm is free again, unless the state itself is past a limit.
- The condition Franka documents is written for commanded angles. The stop here acts on the measured angle, as libfranka's error does. I found no published test of a torque-controlled Franka arm at this limit.
- A controller that keeps the joints inside their range never triggers the stop.
- #741, #589 and #584 conflict with this change in `composite_controller.py`. They already conflict with master there, with the same number of conflicts, so this change adds none.
- Braking is limited by the motor torques, and recovery within an episode is not modelled.

**Tests**

`tests/test_robots/test_joint_limit_stop.py`: the Panda, PandaOmron, xArm7 and iiwa stop, and move again after a saved state is set back and after a reset; the Sawyer does not stop.

## review_answers
1 | Made the stop not outlive a restored state: while an arm is stopped, a joint that is not where its velocity takes it in one step means that a state was set, which ends the stop. Your restore.py now gives the as-is motion in all four cases (0.0000, 0.0000, 0.1846, 0.1868 rad). Added to the test. Key measurement and states of the scene unchanged (seed 7 bf702326; 45 of 45 hashes equal to the demo's). The check alone made a stopped arm cost +5.4 %, so the controller of a stopped arm no longer runs; cost measured again. PR sentence on recorded states corrected | `fix.diff`; `evidence/restore.md`; `runs/ret2/review_restore_fix.txt`; `evidence/hashes.md`; `evidence/cost.md`; `## correctness`, `## cost`, `## pr_text`
2 | Named 741, 589 and 584 in one line of the PR text, and that this fix adds no conflict: merged again with this version, 1, 4 and 2 conflict hunks in `composite_controller.py`, the same as with master alone | `## pr_text` (Please note), `## upstream_status`
