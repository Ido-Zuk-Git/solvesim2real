# Fix door-F01

## case

door-R01 covers the Panda’s ideal torque drive and the separately attachable Franka Hand.

- P1 | Use rated efforts of 87 N·m for joints 1–4 and 12 N·m for joints 5–7.
- P2 | Limit the rate of the gravity-free external command within available motor authority.
- P3 | Count each rigid contact pad in its finger’s aggregate mass properties.
- P4 | Correct the link 7, flange, palm and finger mass properties.
- P5 | Correct the moving arm link mass properties. The same support issue applies to link 0, which moves on mobile mounts.

The human accepted the case with BASE no and requested a correction grounded in measured properties and separate validation of each change. The local branch starts at the case pin and uses independent manufacturer and identification data.

## level

- Engine | MuJoCo takes the supplied inertia tensor as model data and uses the documented inertia-box drag. Its motor control and force clipping implement two distinct operations. An engine-wide inertia adjustment or rate rule would need hardware-specific knowledge. [Fluid dynamics](https://mujoco.readthedocs.io/en/3.9.0/computation/fluid.html) · [Actuation](https://mujoco.readthedocs.io/en/3.9.0/computation/index.html#actuation-model) · [Force implementation](https://github.com/google-deepmind/mujoco/blob/3.9.0/src/engine/engine_forward.c)
- Simulator core | The shared arm control path has the policy request, live actuator bounds and body gravity. The simulation binding can capture actual force when physics advances. Forward dynamics can recompute force after a parameter edit and before the next step, so the snapshot belongs at the end of the step. [Stepping pipeline](https://mujoco.readthedocs.io/en/3.9.0/programming/simulation.html#simulation-loop)
- Model defaults | The Panda and Hand assets own the body moments and motor ratings. The Panda model selects the drive rate automatically. The wrist fit uses the compiled wrist collision geometry, the previous identified mass properties and the modder’s existing range. [Franka control requirements](https://frankarobotics.github.io/docs/robot_specifications.html#torque-control-requirements) · [Franka component parameters](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/robots/fr3/inertials.yaml)
- Special case | Changing the Door policy, contact settings, fluid settings or controller gains would leave the body and drive errors in other environments. The first correction’s asset ablations and the independent wrist and drive replays trace them to the assets and shared arm path. [Original ablations](evidence/ablate.txt) · [Final isolated replays](runs/extra-revision-2/metrics.txt)

## patch

Branch `pjl/door-F01` in `pjl/fixes/runs/upstream`, commit `6760d917886a89f28266ef08c24f8793eab98231`, based on the pinned commit `5ce6643f3092639d08f7b0f90ed1c6a84f50552c`. The R01 base is empty. The staged and committed deltas are both SHA-256 `2163ac848c9bd260977fb75fb1d17769d74eaedc09867ca728fa54de4d5b1b42`. [Patch and export audit](runs/extra-revision-2/resume/verify.txt)

```diff
diff --git a/robosuite/controllers/composite/composite_controller.py b/robosuite/controllers/composite/composite_controller.py
index 423f368c..46d0f27f 100644
--- a/robosuite/controllers/composite/composite_controller.py
+++ b/robosuite/controllers/composite/composite_controller.py
@@ -3,12 +3,14 @@ import re
 from collections import OrderedDict
 from typing import Dict, Optional, Tuple
 
+import mujoco
 import numpy as np
 
 from robosuite.controllers import controller_factory
 from robosuite.models.grippers.gripper_model import GripperModel
 from robosuite.models.robots.robot_model import RobotModel
 from robosuite.utils.binding_utils import MjSim
+from robosuite.utils.control_utils import limit_arm_torques
 from robosuite.utils.ik_utils import IKSolver, get_nullspace_gains
 from robosuite.utils.log_utils import ROBOSUITE_DEFAULT_LOGGER
 
@@ -49,6 +51,8 @@ class CompositeController:
         self.arms = self.robot_model.arms
 
         self._applied_action_dict = {}
+        self._arm_motor_indexes = {}
+        self._last_arm_gravity = {}
 
     def load_controller_config(
         self, part_controller_config, composite_controller_specific_config: Optional[Dict] = None
@@ -66,6 +70,20 @@ class CompositeController:
         self.part_controllers.clear()
         self._action_split_indexes.clear()
         self._init_controllers()
+        if self.robot_model.arm_torque_rate_limit is not None:
+            model = self.sim.model
+            motors_by_joint = {
+                model.joint_name2id(joint): model.actuator_name2id(motor)
+                for joint, motor in zip(self.robot_model.arm_joints, self.robot_model.arm_actuators)
+            }
+            self._arm_motor_indexes = {
+                arm: np.array([motors_by_joint[joint] for joint in self.part_controllers[arm].joint_index])
+                for arm in self.arms
+                if arm in self.part_controllers
+            }
+            # Forward dynamics may be called again after the step with new limits.
+            if self._arm_motor_indexes and self.sim.last_actuator_force is None:
+                self.sim.last_actuator_force = np.zeros(model.nu)
         self._validate_composite_controller_specific_config()
         self.setup_action_split_idx()
 
@@ -103,15 +121,57 @@ class CompositeController:
             controller.set_goal(action)
 
     def reset(self):
+        self._last_arm_gravity.clear()
         for part_name, controller in self.part_controllers.items():
             controller.reset_goal()
 
+    def _limit_arm_torque(self, arm, controller, torque):
+        """Limit the external command before restoring gravity for direct-drive motors."""
+        model, data = self.sim.model, self.sim.data
+        gravity = model.opt.gravity
+        if model.opt.disableflags & mujoco.mjtDisableBit.mjDSBL_GRAVITY:
+            gravity = np.zeros(3)
+
+        now = data.time
+        fresh = arm not in self._last_arm_gravity or now < self._last_arm_gravity[arm][0]
+        motors = self._arm_motor_indexes[arm]
+        if fresh:
+            self._last_arm_gravity[arm] = now, np.zeros(len(motors))
+        previous_time, previous_gravity = self._last_arm_gravity[arm]
+        output = limit_arm_torques(
+            torque if torque is not None else previous_gravity,
+            previous_gravity,
+            self.sim.last_actuator_force,
+            self.robot_model.arm_torque_rate_limit * min(now - previous_time, model.opt.timestep),
+            *controller.actuator_limits,
+            motors,
+            model.actuator_ctrlrange,
+            model.actuator_forcelimited,
+            model.actuator_forcerange,
+            np.asarray(controller.joint_index),
+            gravity,
+            model.jnt_bodyid,
+            model.body_parentid,
+            model.body_mass,
+            data.xipos,
+            data.xanchor,
+            data.xaxis,
+            fresh,
+            torque is not None,
+        )
+        self._last_arm_gravity[arm] = now, previous_gravity
+        return output
+
     def run_controller(self, enabled_parts):
         self.update_state()
         self._applied_action_dict.clear()
         for part_name, controller in self.part_controllers.items():
-            if enabled_parts.get(part_name, False):
-                self._applied_action_dict[part_name] = controller.run_controller()
+            enabled = enabled_parts.get(part_name, False)
+            action = controller.run_controller() if enabled else None
+            if part_name in self._arm_motor_indexes:
+                action = self._limit_arm_torque(part_name, controller, action)
+            if enabled:
+                self._applied_action_dict[part_name] = action
 
         return self._applied_action_dict
 
diff --git a/robosuite/controllers/parts/controller.py b/robosuite/controllers/parts/controller.py
index 2b3b4f58..8c8f5ea2 100644
--- a/robosuite/controllers/parts/controller.py
+++ b/robosuite/controllers/parts/controller.py
@@ -175,26 +175,21 @@ class Controller(object, metaclass=abc.ABCMeta):
                 self._update_single_reference(name, i)
 
     def _update_single_reference(self, name: str, index: int):
-        # TODO: remove if statement once we unify the shapes of variables when num_ref_sites == 1 and num_ref_sites > 1
-        ref_id = self.sim.model.site_name2id(name)
-
-        if self.num_ref_sites == 1:
-            self.ref_pos[:] = np.array(self.sim.data.site_xpos[ref_id])
-            self.ref_ori_mat[:, :] = np.array(self.sim.data.site_xmat[ref_id].reshape([3, 3]))
-            self.ref_pos_vel[:] = np.array(self.sim.data.get_site_xvelp(name))
-            self.ref_ori_vel[:] = np.array(self.sim.data.get_site_xvelr(name))
-            self.J_pos[:, :] = np.array(self.sim.data.get_site_jacp(name).reshape((3, -1))[:, self.qvel_index])
-            self.J_ori[:, :] = np.array(self.sim.data.get_site_jacr(name).reshape((3, -1))[:, self.qvel_index])
-            self.J_full[:, :] = np.vstack([self.J_pos, self.J_ori])
-        else:
-            self.ref_pos[index, :] = np.array(self.sim.data.site_xpos[ref_id])
-            self.ref_ori_mat[index, :, :] = np.array(self.sim.data.site_xmat[ref_id].reshape([3, 3]))
-            self.ref_pos_vel[index, :] = np.array(self.sim.data.get_site_xvelp(name))
-            self.ref_ori_vel[index, :] = np.array(self.sim.data.get_site_xvelr(name))
-
-            self.J_pos[index, :, :] = np.array(self.sim.data.get_site_jacp(name).reshape((3, -1))[:, self.qvel_index])
-            self.J_ori[index, :, :] = np.array(self.sim.data.get_site_jacr(name).reshape((3, -1))[:, self.qvel_index])
-            self.J_full[index, :, :] = np.vstack([self.J_pos[index], self.J_ori[index]])
+        model, data = self.sim.model, self.sim.data
+        ref_id = model.site_name2id(name)
+        # Reuse one site Jacobian for both velocities and the controlled columns.
+        jac = np.zeros((6, model.nv))
+        mujoco.mj_jacSite(model._model, data._data, jac[:3], jac[3:], ref_id)
+
+        # Single-site controllers omit the leading site dimension.
+        slot = Ellipsis if self.num_ref_sites == 1 else index
+        self.ref_pos[slot] = data.site_xpos[ref_id]
+        self.ref_ori_mat[slot] = data.site_xmat[ref_id].reshape(3, 3)
+        self.ref_pos_vel[slot] = np.dot(jac[:3], data.qvel)
+        self.ref_ori_vel[slot] = np.dot(jac[3:], data.qvel)
+        self.J_full[slot] = jac[:, self.qvel_index]
+        self.J_pos[slot] = self.J_full[slot][:3]
+        self.J_ori[slot] = self.J_full[slot][3:]
 
     def update(self, force=False):
         """
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb946348..810cd0e4 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -13,7 +13,8 @@
     <worldbody>
         <body name="right_gripper" pos="0 0 0" quat="0.707107 0 0 -0.707107">
             <site name="ft_frame" pos="0 0 0" size="0.01 0.01 0.01" rgba="1 0 0 1" type="sphere" group="1"/>
-            <inertial pos="0 0 0.17" quat="0.707107 0.707107 0 0" mass="0.3" diaginertia="0.09 0.07 0.05" />
+            <!-- franka_description, end_effectors/franka_hand/inertials.yaml (7aeeddc4). Rotate with hand mesh (+90 deg). -->
+            <inertial pos="-0.0119128 -0.0000376 0.0207260" mass="0.6544" fullinertia="0.00030 0.00186 0.00174 0.00000 2e-05 0"/>
             <geom pos="0 0 0." quat="0.707107 0 0 0.707107" type="mesh" contype="0" conaffinity="0" group="1" mesh="hand_vis" name="hand_visual" rgba="1 1 1 1" />
             <geom pos="0 0 0." quat="0.707107 0 0 0.707107" type="mesh" mesh="hand"  group="0" name="hand_collision"/>
             <!-- This site was added for visualization. -->
@@ -26,22 +27,23 @@
                 <site name="grip_site_cylinder" pos="0 0 0" size="0.005 10" rgba="0 1 0 0.3" type="cylinder" group="1"/>
             </body>
             <body name="leftfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
-                <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
+                <!-- Finger inertias include the fixed pads. The right mesh is rotated 180 deg about z. -->
+                <inertial pos="0 0.0152850 0.0219675" mass="0.0291" fullinertia="0.00000849 0.00000853 0.00000177 0.00000000 0.00000000 -0.00000106"/>
                 <joint name="finger_joint1" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="0.0 0.04" damping="100" armature="1.0" frictionloss="1.0"/>
                 <geom type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger1_visual" rgba="0.499 0.499 0.499 1" />
                 <geom type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger1_collision"/>
                 <body name="finger_joint1_tip" pos="0 0.0085 0.056">
-                    <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
+                    <inertial pos="0 0 0" mass="0" diaginertia="0 0 0"/>
                     <geom size="0.008 0.004 0.008" pos="0 -0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad_collision"/>
                 </body>
             </body>
             <body name="rightfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
-                <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
+                <inertial pos="0 -0.015285 0.0219675" mass="0.0291" fullinertia="0.00000849 0.00000853 0.00000177 0.00000000 0.00000000 1.06e-06"/>
                 <joint name="finger_joint2" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="-0.04 0.0" damping="100" armature="1.0" frictionloss="1.0"/>
                 <geom quat="0 0 0 1" type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger2_visual" rgba="0.499 0.499 0.499 1" />
                 <geom quat="0 0 0 1" type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger2_collision"/>
                 <body name="finger_joint2_tip" pos="0 -0.0085 0.056">
-                    <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
+                    <inertial pos="0 0 0" mass="0" diaginertia="0 0 0"/>
                     <geom size="0.008 0.004 0.008" pos="0 0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad_collision"/>
                 </body>
             </body>
diff --git a/robosuite/models/assets/robots/panda/robot.xml b/robosuite/models/assets/robots/panda/robot.xml
index 369cd416..4a928f22 100644
--- a/robosuite/models/assets/robots/panda/robot.xml
+++ b/robosuite/models/assets/robots/panda/robot.xml
@@ -3,11 +3,11 @@
   <compiler angle="radian"/>
   <actuator>
     <!-- Physical limits of the actuator. -->
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint1" name="torq_j1"/>
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint2" name="torq_j2"/>
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint3" name="torq_j3"/>
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint4" name="torq_j4"/>
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint5" name="torq_j5"/>
+    <motor ctrllimited="true" ctrlrange="-87.0 87.0" joint="joint1" name="torq_j1"/>
+    <motor ctrllimited="true" ctrlrange="-87.0 87.0" joint="joint2" name="torq_j2"/>
+    <motor ctrllimited="true" ctrlrange="-87.0 87.0" joint="joint3" name="torq_j3"/>
+    <motor ctrllimited="true" ctrlrange="-87.0 87.0" joint="joint4" name="torq_j4"/>
+    <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint5" name="torq_j5"/>
     <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint6" name="torq_j6"/>
     <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint7" name="torq_j7"/>
   </actuator>
@@ -137,7 +137,8 @@
       <!-- mount attached here -->
       <body name="link0" pos="0 0 0">
         <site name="right_center" pos="0 0 0" size="0.01" rgba="1 0.3 0.3 1" group="2"/>
-        <inertial pos="0 0 0.05" mass="4" diaginertia="0.4 0.4 0.4"/>
+        <!-- Masses from franka_description robots/fr3 (7aeeddc4), as advised in issue 23. -->
+        <inertial pos="-0.0172 0.0004 0.0745" mass="2.3966" fullinertia="0.0090 0.0115 0.0085 0.0000 0.0020 0.0000"/>
         <geom mesh="link0_vis_0" material="Shell010_001" type="mesh" contype="0" conaffinity="0" group="1"/>
         <geom mesh="link0_vis_1" material="Shell009_001" type="mesh" contype="0" conaffinity="0" group="1"/>
         <geom mesh="link0_vis_2" material="Shell003_001" type="mesh" contype="0" conaffinity="0" group="1"/>
@@ -152,17 +153,18 @@
         <geom mesh="link0_vis_11" material="Part__Feature017_001" type="mesh" contype="0" conaffinity="0" group="1"/>
         <geom type="mesh" group="0" mesh="link0" name="link0_collision"/>
         <body name="link1" pos="0 0 0.333">
-          <inertial pos="0 0 -0.07" mass="3" diaginertia="0.3 0.3 0.3"/>
+          <!-- Gaz et al. (doi:10.1109/LRA.2019.2931248) link dynamics fitted inside the collision hulls. -->
+          <inertial pos="0.0018978275 -0.0151893791 -0.0595103057" mass="2.9274653454" fullinertia="0.01629056555 0.01685273823 0.00251209084 -0.00004372522 0.00035936818 0.00013471525"/>
           <joint name="joint1" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
           <geom material="Part__Feature_001" mesh="link1_vis" type="mesh" contype="0" conaffinity="0" group="1"/>
           <geom type="mesh" group="0" mesh="link1" name="link1_collision"/>
           <body name="link2" pos="0 0 0" quat="0.707107 -0.707107 0 0">
-            <inertial pos="0 -0.1 0" mass="3" diaginertia="0.3 0.3 0.3"/>
+            <inertial pos="-0.0008263800 -0.0444365469 0.0373726165" mass="2.9355370338" fullinertia="0.03809929353 0.01366410338 0.03637774153 -0.00179982785 0.00475080353 -0.00478266762"/>
             <joint name="joint2" pos="0 0 0" axis="0 0 1" limited="true" range="-1.7628 1.7628" damping="0.1"/>
             <geom material="Part__Feature024" mesh="link2_vis" type="mesh" contype="0" conaffinity="0" group="1"/>
             <geom type="mesh" group="0" mesh="link2" name="link2_collision"/>
             <body name="link3" pos="0 -0.316 0" quat="0.707107 0.707107 0 0">
-              <inertial pos="0.04 0 -0.05" mass="2" diaginertia="0.2 0.2 0.2"/>
+              <inertial pos="0.0336208241 0.0544651955 -0.0311581042" mass="2.2449013699" fullinertia="0.01932795001 0.01759320575 0.01240884861 -0.00473221446 -0.00720182696 -0.00762034587"/>
               <joint name="joint3" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
               <geom mesh="link3_vis_0" material="Part__Feature003_004_001_002" type="mesh" contype="0" conaffinity="0" group="1"/>
               <geom mesh="link3_vis_1" material="Part__Feature002_007_001_002" type="mesh" contype="0" conaffinity="0" group="1"/>
@@ -170,7 +172,7 @@
               <geom mesh="link3_vis_3" material="Part__Feature_001_001_001_002" type="mesh" contype="0" conaffinity="0" group="1"/>
               <geom type="mesh" group="0" mesh="link3" name="link3_collision"/>
               <body name="link4" pos="0.0825 0 0" quat="0.707107 0.707107 0 0">
-                <inertial pos="-0.04 0.05 0" mass="2" diaginertia="0.2 0.2 0.2"/>
+                <inertial pos="-0.0370337885 0.0591172963 0.0358881537" mass="2.6155955791" fullinertia="0.01600507164 0.01405147715 0.01912698104 0.00475357158 -0.00031822728 0.00373123913"/>
                 <joint name="joint4" pos="0 0 0" axis="0 0 1" limited="true" range="-3.0718 -0.0698" damping="0.1"/>
                 <geom mesh="link4_vis_0" material="Part__Feature001_001_003_001" type="mesh" contype="0" conaffinity="0" group="1"/>
                 <geom mesh="link4_vis_1" material="Part__Feature003_001_003_001" type="mesh" contype="0" conaffinity="0" group="1"/>
@@ -178,14 +180,14 @@
                 <geom mesh="link4_vis_3" material="Part__Feature_002_003_001" type="mesh" contype="0" conaffinity="0" group="1"/>
                 <geom type="mesh" group="0" mesh="link4" name="link4_collision"/>
                 <body name="link5" pos="-0.0825 0.384 0" quat="0.707107 -0.707107 0 0">
-                  <inertial pos="0 0 -0.15" mass="2" diaginertia="0.2 0.2 0.2"/>
+                  <inertial pos="-0.0063459767 0.0354030706 -0.1144695325" mass="2.3271207594" fullinertia="0.04429446462 0.03946525606 0.00859671747 -0.00180718188 -0.00301103734 -0.00731611533"/>
                   <joint name="joint5" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.1"/>
                   <geom mesh="link5_vis_0" material="Shell001_001_001_003" type="mesh" contype="0" conaffinity="0" group="1"/>
                   <geom mesh="link5_vis_1" material="Shell_001_001_003" type="mesh" contype="0" conaffinity="0" group="1"/>
                   <geom mesh="link5_vis_2" material="Part__Feature_002_004_003" type="mesh" contype="0" conaffinity="0" group="1"/>
                   <geom type="mesh" group="0" mesh="link5" name="link5_collision"/>
                   <body name="link6" pos="0 0 0" quat="0.707107 0.707107 0 0">
-                    <inertial pos="0.06 0 0" mass="1.5" diaginertia="0.1 0.1 0.1"/>
+                    <inertial pos="0.0602132465 -0.0047687732 0.0080297888" mass="1.8170376524" fullinertia="0.00749781952 0.00754826484 0.01201848401 0.00014595717 0.00063395494 0.00003957939"/>
                     <joint name="joint6" pos="0 0 0" axis="0 0 1" limited="true" range="-0.0175 3.7525" damping="0.01"/>
                     <geom mesh="link6_vis_0" material="Shell006_003_002_001" type="mesh" contype="0" conaffinity="0" group="1"/>
                     <geom mesh="link6_vis_1" material="Shell011_002_002_001" type="mesh" contype="0" conaffinity="0" group="1"/>
@@ -206,7 +208,7 @@
                     <geom mesh="link6_vis_16" material="Shell012_002_002_001" type="mesh" contype="0" conaffinity="0" group="1"/>
                     <geom type="mesh" group="0" mesh="link6" name="link6_collision"/>
                     <body name="link7" pos="0.088 0 0" quat="0.707107 0.707107 0 0">
-                      <inertial pos="0 0 0.08" mass="0.5" diaginertia="0.05 0.05 0.05"/>
+                      <inertial pos="0.0128283526 -0.0042959401 0.0957453911" mass="0.6271432862" quat="0.54399842538676513 0.371727302336054 -0.60168039843251786 0.45151436745331719" diaginertia="0.0021021080136825058 0.0020369033254066522 0.00015108172950082898"/>
                       <joint name="joint7" pos="0 0 0" axis="0 0 1" limited="true" range="-2.8973 2.8973" damping="0.01"/>
                       <geom mesh="link7_vis_0" material="Part__Mirroring004_004_002" type="mesh" contype="0" conaffinity="0" group="1"/>
                       <geom mesh="link7_vis_1" material="Part__Mirroring001_004_002" type="mesh" contype="0" conaffinity="0" group="1"/>
@@ -219,7 +221,7 @@
                       <!-- rotate 135deg to align physically to the tool-->
                       <geom type="mesh" group="0" mesh="link7" name="link7_collision"/>
                       <body name="right_hand" pos="0 0 0.1065" quat="0.924 0 0 -0.383">
-                        <inertial pos="0 0 0" mass="0.5" diaginertia="0.05 0.05 0.05"/>
+                        <!-- The tool frame has no payload of its own. -->
                         <!-- This camera points out from the eef. -->
                         <camera mode="fixed" name="eye_in_hand" pos="0.05 0 0" quat="0 0.707108 0.707108 0" fovy="75"/>
                         <!-- to add gripper -->
diff --git a/robosuite/models/robots/manipulators/panda_robot.py b/robosuite/models/robots/manipulators/panda_robot.py
index 413697e2..38b95c4e 100644
--- a/robosuite/models/robots/manipulators/panda_robot.py
+++ b/robosuite/models/robots/manipulators/panda_robot.py
@@ -13,6 +13,8 @@ class Panda(ManipulatorModel):
     """
 
     arms = ["right"]
+    # libfranka, include/franka/rate_limiting.h (kMaxTorqueRate, kLimitEps).
+    arm_torque_rate_limit = 1000.0 - 1e-3
 
     def __init__(self, idn=0):
         super().__init__(xml_path_completion("robots/panda/robot.xml"), idn=idn)
diff --git a/robosuite/models/robots/robot_model.py b/robosuite/models/robots/robot_model.py
index c41319f2..2e901ac1 100644
--- a/robosuite/models/robots/robot_model.py
+++ b/robosuite/models/robots/robot_model.py
@@ -63,6 +63,9 @@ class RobotModel(MujocoXMLModel, metaclass=RobotModelMeta):
         idn (int or str): Number or some other unique identification string for this robot instance
     """
 
+    # Maximum rate of change of gravity-free arm commands (Nm/s), if specified.
+    arm_torque_rate_limit = None
+
     def __init__(self, fname: str, idn=0):
         super().__init__(fname, idn=idn)
 
diff --git a/robosuite/utils/binding_utils.py b/robosuite/utils/binding_utils.py
index 0859d0cc..1de63648 100644
--- a/robosuite/utils/binding_utils.py
+++ b/robosuite/utils/binding_utils.py
@@ -1073,6 +1073,7 @@ class MjSim:
 
         # offscreen render context object
         self._render_context_offscreen = None
+        self.last_actuator_force = None
 
     @classmethod
     def from_xml_string(cls, xml):
@@ -1089,6 +1090,8 @@ class MjSim:
     def reset(self):
         """Reset simulation."""
         mujoco.mj_resetData(self.model._model, self.data._data)
+        if self.last_actuator_force is not None:
+            self.last_actuator_force.fill(0)
 
     def forward(self):
         """Forward call to synchronize derived quantities."""
@@ -1097,6 +1100,8 @@ class MjSim:
     def step(self, with_udd=True):
         """Step simulation."""
         mujoco.mj_step(self.model._model, self.data._data)
+        if self.last_actuator_force is not None:
+            np.copyto(self.last_actuator_force, self.data.actuator_force)
 
     def step1(self):
         """Step1 (before actions are set)."""
@@ -1105,6 +1110,8 @@ class MjSim:
     def step2(self):
         """Step2 (after actions are set)."""
         mujoco.mj_step2(self.model._model, self.data._data)
+        if self.last_actuator_force is not None:
+            np.copyto(self.last_actuator_force, self.data.actuator_force)
 
     def render(
         self,
diff --git a/robosuite/utils/control_utils.py b/robosuite/utils/control_utils.py
index 18cc0a6b..f904e44a 100644
--- a/robosuite/utils/control_utils.py
+++ b/robosuite/utils/control_utils.py
@@ -4,6 +4,64 @@ import robosuite.utils.transform_utils as trans
 from robosuite.utils.numba import jit_decorator
 
 
+@jit_decorator
+def limit_arm_torques(
+    torque,
+    previous_gravity,
+    last_force,
+    change,
+    low,
+    high,
+    motors,
+    ctrl_range,
+    force_limited,
+    force_range,
+    joints,
+    gravity,
+    body_id,
+    parent,
+    mass,
+    com,
+    anchor,
+    axis,
+    fresh,
+    enabled,
+):
+    """Limit unit-gear direct motors and record holding torque for the next physics step."""
+    output = np.empty_like(previous_gravity)
+    gx, gy, gz = gravity
+    for i, joint in enumerate(joints):
+        # Sum live first moments about the hinge. DynamicsModder can change
+        # body masses without updating the compiled subtree masses.
+        body = body_id[joint]
+        x = y = z = 0.0
+        for b in range(body, len(mass)):
+            if b > body and parent[b] < body:  # End of this depth-first subtree.
+                break
+            x += mass[b] * (com[b, 0] - anchor[joint, 0])
+            y += mass[b] * (com[b, 1] - anchor[joint, 1])
+            z += mass[b] * (com[b, 2] - anchor[joint, 2])
+        ax, ay, az = axis[joint]
+        holding = ax * (gy * z - gz * y) + ay * (gz * x - gx * z) + az * (gx * y - gy * x)
+        if enabled:
+            motor = motors[i]
+            previous = 0.0 if fresh else last_force[motor] - previous_gravity[i]
+            # The recommendation yields to slew. The motor's achievable force is
+            # the control interval (also enforced by Robot) after force clipping.
+            command = min(max(torque[i] - holding, low[i]), high[i])
+            command = min(max(command, previous - change), previous + change)
+            ctrl_low, ctrl_high = ctrl_range[motor]
+            motor_low, motor_high = ctrl_low, ctrl_high
+            if force_limited[motor]:
+                force_low, force_high = force_range[motor]
+                motor_low = min(max(ctrl_low, force_low), force_high)
+                motor_high = min(max(ctrl_high, force_low), force_high)
+            force = min(max(command + holding, motor_low), motor_high)
+            output[i] = min(max(force, ctrl_low), ctrl_high)
+        previous_gravity[i] = holding
+    return output
+
+
 @jit_decorator
 def nullspace_torques(mass_matrix, nullspace_matrix, initial_joint, joint_pos, joint_vel, joint_kp=10):
     """
diff --git a/tests/test_robots/test_panda.py b/tests/test_robots/test_panda.py
new file mode 100644
index 00000000..64fd4d74
--- /dev/null
+++ b/tests/test_robots/test_panda.py
@@ -0,0 +1,241 @@
+"""Check the Panda's drive at physics frequency and its finger assembly after compilation."""
+
+import mujoco
+import numpy as np
+import pytest
+
+import robosuite as suite
+from robosuite.controllers import load_composite_controller_config
+from robosuite.utils.mjmod import DynamicsModder
+
+
+@pytest.mark.parametrize("scenario", ["normal", "resume", "mass"])
+def test_panda_drive(scenario):
+    env = suite.make(
+        "Lift", robots="Panda", has_offscreen_renderer=False, use_camera_obs=False, hard_reset=False, seed=0
+    )
+    try:
+        for disable_gravity in (False, True):
+            env.reset()
+            robot = env.robots[0]
+            model, data = env.sim.model._model, env.sim.data._data
+            if scenario == "mass":
+                wrist = model.body("robot0_link7")
+                modder = DynamicsModder(env.sim)
+                modder.mod_mass(wrist.name, 1.02 * wrist.mass[0])
+                modder.update()
+            if disable_gravity:
+                model.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_GRAVITY
+            joints = robot.arm_joint_indexes
+            dofs = model.jnt_dofadr[joints]
+            limits = np.array([87, 87, 87, 87, 12, 12, 12])
+            np.testing.assert_array_equal(robot.torque_limits, [-limits, limits])
+            # Drive into saturation, then reverse. Recover gravity independently at zero velocity.
+            static = mujoco.MjData(model)
+            previous = np.zeros_like(limits)
+            peak = np.zeros_like(limits)
+            reverse = 30 if scenario == "resume" else 60
+            held = None
+            for i in range(170):
+                # Hold the moving arm for one policy interval, then reverse.
+                enabled = scenario != "resume" or not 5 <= i < reverse
+                robot.enable_parts(right=enabled)
+                env.sim.step1()
+                static.qpos[:] = data.qpos
+                mujoco.mj_forward(model, static)
+                target = np.full(7, 100.0 if i < reverse else -100.0)
+                robot.part_controllers["right"].run_controller = lambda: target
+                robot.control(np.zeros(robot.action_dim))
+                env.sim.step2()
+                torque = data.qfrc_actuator[dofs]
+                command = torque - static.qfrc_bias[dofs]
+                assert np.all(abs(torque) <= limits)
+                assert np.all(abs(command) <= limits + 1e-10)
+                assert np.all(abs(command - previous) < 1000 * model.opt.timestep)
+                if i == 0:
+                    np.testing.assert_allclose(command, 0, atol=1e-10)
+                if not enabled:
+                    np.testing.assert_array_equal(torque, held)
+                held = torque.copy()
+                peak = np.maximum(peak, abs(torque))
+                previous = command
+            if scenario == "normal":
+                np.testing.assert_allclose(peak, limits)
+            del static, model, data
+    finally:
+        env.close()
+
+
+def test_panda_torque_rate_at_reenable():
+    config = load_composite_controller_config(robot="Panda")
+    limits = np.array([87] * 4 + [12] * 3)
+    config["body_parts"]["right"].update(type="JOINT_TORQUE", output_min=(-limits).tolist(), output_max=limits.tolist())
+    env = suite.make(
+        "Lift",
+        robots="Panda",
+        controller_configs=config,
+        control_freq=10,
+        initialization_noise=None,
+        has_offscreen_renderer=False,
+        use_camera_obs=False,
+        seed=3,
+    )
+    try:
+        env.reset()
+        robot = env.robots[0]
+        model, data = env.sim.model._model, env.sim.data._data
+        dofs = model.jnt_dofadr[robot.arm_joint_indexes]
+        static = mujoco.MjData(model)
+        step2 = env.sim.step2
+        samples = []
+
+        def record_step():
+            static.qpos[:] = data.qpos
+            mujoco.mj_forward(model, static)
+            step2()
+            samples.append((data.qfrc_actuator[dofs], static.qfrc_bias[dofs], robot.enabled("right")))
+
+        env.sim.step2 = record_step
+        for step, value in enumerate([-0.122] * 5 + [1, 0, 0]):
+            robot.enable_parts(right=step != 6)
+            action = np.zeros(env.action_dim)
+            action[1] = value
+            env.step(action)
+
+        motor, gravity, enabled = map(np.array, zip(*samples))
+        command = motor - gravity
+        np.testing.assert_allclose(command[0], 0, atol=1e-10)
+        np.testing.assert_array_equal(np.flatnonzero(~enabled), np.arange(300, 350))
+        np.testing.assert_array_equal(motor[300:350], np.broadcast_to(motor[299], (50, len(limits))))
+        assert np.all(abs(motor) <= limits)
+        # Joint 2 can meet the rate limit after the hold only by exceeding the recommendation.
+        assert command[349, 1] - limits[1] > 1000 * model.opt.timestep
+        assert command[350, 1] > limits[1]
+        assert command[351, 1] <= limits[1]
+        assert np.all(abs(np.diff(command, axis=0)) < 1000 * model.opt.timestep)
+    finally:
+        env.close()
+
+
+@pytest.mark.parametrize("sign,lite_physics", [(1, True), (-1, False)])
+def test_panda_torque_rate_at_live_motor_limits(sign, lite_physics):
+    config = load_composite_controller_config(robot="Panda")
+    limits = np.array([87] * 4 + [12] * 3)
+    config["body_parts"]["right"].update(type="JOINT_TORQUE", output_min=(-limits).tolist(), output_max=limits.tolist())
+    env = suite.make(
+        "Lift",
+        robots="Panda",
+        controller_configs=config,
+        control_freq=500,
+        initialization_noise=None,
+        has_offscreen_renderer=False,
+        use_camera_obs=False,
+        hard_reset=False,
+        lite_physics=lite_physics,
+        seed=3,
+    )
+    try:
+        env.reset()
+        robot = env.robots[0]
+        model, data = env.sim.model._model, env.sim.data._data
+        static = mujoco.MjData(model)
+        actuator = robot._ref_arm_joint_actuator_indexes[4]
+        dof = model.jnt_dofadr[robot.arm_joint_indexes[4]]
+        model.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_GRAVITY
+        action = np.zeros(env.action_dim)
+        action[4] = sign
+        controller = robot.part_controllers["right"]
+        run_controller = controller.run_controller
+        request = None
+
+        def record_request():
+            nonlocal request
+            torque = run_controller()
+            request = torque[4]
+            return torque
+
+        controller.run_controller = record_request
+        previous = 0.0
+
+        def step(ctrl_cap=12, force_cap=None, enabled=True, narrow_control=False):
+            nonlocal previous
+            control = [-ctrl_cap, ctrl_cap]
+            if narrow_control:
+                control = sorted([5 * sign, ctrl_cap * sign])
+            model.actuator_ctrlrange[actuator] = control
+            model.actuator_forcelimited[actuator] = force_cap is not None
+            if force_cap is not None:
+                model.actuator_forcerange[actuator] = [-force_cap, force_cap]
+            reachable = np.clip(control, -force_cap, force_cap) if force_cap is not None else control
+
+            robot.enable_parts(right=enabled)
+            static.qpos[:] = data.qpos
+            mujoco.mj_forward(model, static)
+            gravity = static.qfrc_bias[dof]
+            time, held = data.time, data.ctrl[actuator]
+            env.step(action.copy())
+            np.testing.assert_allclose(data.time - time, model.opt.timestep)
+            applied = data.actuator_force[actuator]
+            np.testing.assert_equal(applied, data.qfrc_actuator[dof])
+            if enabled:
+                radius = (1000 - 1e-3) * model.opt.timestep if time else 0
+                low, high = np.array(reachable) - gravity
+                slew_low, slew_high = np.clip([previous - radius, previous + radius], low, high)
+                goal = np.clip(request - gravity, -limits[4], limits[4])
+                expected = np.clip(goal, slew_low, slew_high) + gravity
+                np.testing.assert_allclose(applied, expected, atol=1e-10, rtol=0)
+            else:
+                assert data.ctrl[actuator] == held
+                expected = (
+                    np.clip(held, *control)
+                    if force_cap is None
+                    else np.clip(np.clip(held, *control), -force_cap, force_cap)
+                )
+                np.testing.assert_equal(applied, expected)
+            previous = applied - gravity
+            return applied
+
+        for _ in range(16):
+            step()
+        for _ in range(2):
+            assert step(ctrl_cap=3) == 3 * sign
+            np.testing.assert_allclose(step(), 4.999998 * sign, atol=1e-10, rtol=0)
+            step()
+            assert step(force_cap=3, narrow_control=True) == 3 * sign
+            assert data.ctrl[actuator] == 5 * sign
+            np.testing.assert_allclose(step(), 4.999998 * sign, atol=1e-10, rtol=0)
+            step()
+        model.opt.disableflags &= ~int(mujoco.mjtDisableBit.mjDSBL_GRAVITY)
+        step()
+        assert step(force_cap=3, enabled=False) == 3 * sign
+        assert abs(data.ctrl[actuator]) > 3
+        step(ctrl_cap=2, enabled=False)
+        # Full forward recomputes force from held ctrl under the restored bounds.
+        # Only the force from the completed derated step belongs in slew history.
+        step()
+        step()
+    finally:
+        env.close()
+
+
+def test_panda_inertias():
+    env = suite.make("Lift", robots="Panda", has_offscreen_renderer=False, use_camera_obs=False)
+    try:
+        model = env.sim.model._model
+        assert model.body("robot0_right_hand").mass[0] == 0
+        for i in range(1, 8):
+            link = model.body(f"robot0_link{i}")
+            # Bound the trace by twice the mass times the squared radius of the collision mesh.
+            geom = model.geom(f"robot0_link{i}_collision")
+            assert link.inertia.sum() <= 2 * link.mass[0] * geom.rbound[0] ** 2
+            # Worst case under DynamicsModder's independent +/-2% perturbations.
+            small, medium, large = sorted(link.inertia)
+            assert 1.02 * large < 0.98 * (small + medium)
+        for i, side in enumerate(("left", "right"), 1):
+            finger = model.body(f"gripper0_right_{side}finger")
+            pad = model.body(f"gripper0_right_finger_joint{i}_tip")
+            assert pad.mass[0] == 0
+            assert finger.mass[0] == 0.0291
+            np.testing.assert_allclose(finger.inertia.sum(), 1.879e-5)
+    finally:
+        env.close()
```

## upstream_status

The initial correction’s fetch of origin master resolved to the R01 pin 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. The authorized return stays on that pin. The hardware complaint and the pad-focused upstream work were recorded in the initial search along with related simulator and engine discussions. [robosuite #853](https://github.com/ARISE-Initiative/robosuite/issues/853) · [robosuite #855](https://github.com/ARISE-Initiative/robosuite/pull/855) · [Archived report](runs/extra-revision-2/previous-fix.md#upstream_status)

## tests

The saved clean pin run has 261 passes, 61 skips and zero failures. The earlier independent pin run counted the same results before a wrapper teardown error. The pinned tree is byte-verified against the simulator commit. [Original clean baseline](runs/pre-rss.log) · [Independent baseline](runs/review/extra-revision-1/A0.pytest.log) · [Export audit](runs/extra-revision-2/resume/verify.txt)

Both signed live-limit regressions and the original pause regression pass individually on the final export. Running the two signed regressions against the returned export produces both expected failures at the torque restoration assertion. flake8's strict check reports zero. Black and isort each flag the existing `robosuite/models/grippers/suction_gripper.py` finding also present on the pin. [Focused final runs](runs/extra-revision-2) · [Prior-code regression log](runs/extra-revision-2/resume/prior-live-regressions.log) · [Baseline style](runs/review/extra-revision-1/tests.log)

The full final suite exited 0 with 268 passes, 61 skips and zero failures. It used the scene interpreter and verified final export with EGL, JIT disabled as in the upstream suite, and the existing 4,608 MiB resident-memory guard inside the single slot. Peak RSS was 3,877.45 MiB. The suite retains the same number of skips and warnings as the saved pin run. [Final pytest log](runs/extra-revision-2/full-pytest.log) · [Style and exit status](runs/extra-revision-2/resume/tests.log)

```bash
N=pjl/fixes/door-F01/runs/extra-revision-2
python3 -B "$N/resume/verify.py"
bash "$N/resume/checks.sh"
python3 -B "$N/resume/validate.py"
bash "$N/tests.sh"
```

## generality

The asset correction follows the Panda arm and the Franka Hand when separately mounted. The drive correction follows the model’s rate declaration and the installed arm controller. It applies to stock unit-gear, unit-gain Panda joint motors in fixed, paired and mobile configurations. Their simulator records actuator force immediately after either stepping path. Models without a rate declaration allocate no force snapshot. The shared Jacobian reuse was checked against the pin for both single-site and multi-site reference layouts. [Asset survey and original spread](evidence/spread.md) · [Jacobian check](runs/extra-revision-2/reference.txt)

The asset survey traced Panda derivatives through the compositional model and the Panda gripper through its independent asset loader. The arm selects the drive rule through the Panda model's torque-rate declaration and installed arm parts. The hand correction selects the Franka Hand asset on any arm. Stock Panda devices use unit-gear, unit-gain motors. A Panda with another tool still gets the arm fix. A Sawyer fitted with the Franka Hand gets the hand fix. The direct MuJoCo control interface bypasses the robosuite drive rule. The manually disabled part can still be clipped by the engine, and its last applied force supplies the next enabled update. [Original survey and commands](runs/extra-revision-2/previous-fix.md#generality)

The tested spread includes the bare Panda in NutAssemblySquare, Franka Hand on Sawyer in Stack, PandaOmron with the Rethink gripper in Lift, two Pandas in TwoArmLift, Panda and IIWA versions of ToolHang, stock dynamics variation in Lift, full-step Wipe, and Lift with both an arm pause and live control/force bounds. Default Sawyer in PickPlaceCan and Lift and IIWA in ToolHang are the controls. [Workloads and executable mapping](runs/extra-revision-2/cost.py) · [Spread actions](evidence/spread.py)

The five rerun Lift probes cover startup, a short disable/re-enable, initial mass variation, the same variation with refreshed constants, and further live mass changes. Their largest interval rate is 999.999 N·m/s in each run. Independent zero-speed inverse dynamics and direct gravity sums agree to within 2.14 × 10⁻¹⁴ N·m in those checks. The 100 additional wrist draws stay inside the triangle inequalities. The corner witnesses supply the geometric coverage. [Transitions](runs/extra-revision-2/resume) · [Stock exact draw](evidence/extra-revision-2/wrist-draw.json)

The measured unchanged-state controls are IIWA ToolHang and the two Sawyer workloads using stock grippers. Both sides reproduce the same integration hashes at every repeat. The separate Sawyer–Franka Hand rollout changes hash with the hand asset. Its two 0.010 kg pad bodies become massless contact frames in the identified finger assemblies. [Verified sample hashes](evidence/extra-revision-2/cost-samples.tsv)

| Workload | Pin hash prefix | Final hash prefix | Final peak J5 motor (N·m) | Final peak sampled rate (N·m/s) |
|---|---|---|---:|---:|
| NutAssemblySquare, bare Panda | a48b392d5cd7 | baa3b79b1ffd | 12 | 999.999 |
| Stack, Sawyer with Franka Hand | b3f22b03a95c | 3fea9127d6ab | — | — |
| ToolHang, IIWA | 262afa5ae5be | 262afa5ae5be | — | — |
| Lift, Panda torque pause | 603fc1b179b6 | 3ee011edddf9 | 0.3362 | 999.999 |
| Lift, PandaOmron | d631a01ddbb0 | 512370a52174 | 12 | 999.999 |
| PickPlaceCan, Sawyer | 07ed99216f74 | 07ed99216f74 | — | — |
| TwoArmLift, two Pandas | ff924497e5bf | a6996327c50e | 12, 12 | 999.999 |
| ToolHang, Panda | 62c0c80fad9f | 54e89d7d1bf4 | 12 | 999.999 |
| Lift, Sawyer | c4f54c20055f | c4f54c20055f | — | — |
| Lift, randomized Panda | 89f59b03ea96 | f038c684908b | 12 | 999.999 |
| Wipe, Panda full physics | a1808b5539f4 | ddbda2c177c6 | 12 | 999.999 enabled |
| Lift, Panda live motor limits | cf83d7b9a8d7 | 235db82a6e66 | 12 | See signed restoration check |

The first pair of each rollout reports zero solver warnings on both sides. The relative motions of the mobile Panda and its Rethink tool still produce substantial fluid load under the original tool asset. The sampled peak absolute J5 fluid torque is 6.2433 N·m on the pin and 8.9510 N·m on its changed final trajectory. The two Panda hands on TwoArmLift see peaks of 0.000308 and 0.000416 N·m under the final asset. These numbers describe trajectories with different poses and velocities. The fixed-state causal substitution is the Door check below. [Raw spread rows with inputs, forces and contacts](runs/extra-revision-2/cost)

## cost

Fresh serial AB/BA timings compare the pin (A) with the frozen patch (B) over 216 pairs. Door supplies three fixed recordings. Four initial pairs per recording give twelve scene pairs with the original no-log commands. The other rows run the named scripted workload in a fresh process and include startup. The live-limit workload runs 480 physics steps with alternating signs, derating, force clipping and disabled intervals. [Runner and commands](evidence/extra-revision-2/README.md) · [Timing plan](runs/extra-revision-2/timing-plan.md) · [Every sample and process log path](evidence/extra-revision-2/cost-samples.tsv)

The follow-up retained 417.82 s for IIWA ToolHang, 2,970.37 s for PickPlaceCan, and 3,566.80 s for Panda ToolHang despite ordinary repeats taking seconds. The IIWA and PickPlaceCan state hashes are identical across A and B. Later pairs returned to the usual duration range. This variation limits attribution of wall-time changes to the patch. [Complete follow-up log](runs/extra-revision-2/resume/followup-1.log)

The 5% runtime limit is exceeded in the measured medians for Door seed 1 (+5.40%), Door seed 2 (+6.76%), Lift, PandaOmron (+11.36%).
Every leave-one-pair estimate remains above the limit for Door seed 2, Lift, PandaOmron. The frozen patch fails F2 on timing.
After three follow-up blocks the leave-one-pair ranges still cross the limit for Door seed 1, Lift, randomized Panda. Their threshold status remains sensitive to timing variation.

Peak RSS ranges overlap or decrease on the unchanged-trajectory controls.
The largest active median RSS change is +21.99 MiB for TwoArmLift, two Pandas. The actual-force history uses one optional double-precision array sized to the simulation's actuator count. Peak process RSS also includes allocations from simulation, imports and JIT. Measurements cover the whole workload and cannot attribute a process-level difference to the array alone.

Medians are followed by the observed min and max. The resampling and leave-one-pair columns report percent changes.

| Workload | Pairs | A wall (s) | B wall (s) | Δ | Paired bootstrap 95% | Leave one pair out | A peak RSS (MiB) | B peak RSS (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Door seed 0 | 4 | 7.185[6.410,10.190] | 6.700[6.450,7.230] | -6.75% | [-29.05,+0.62] | [-7.08,-6.40] | 790.850[734.100,815.000] | 759.150[743.400,795.300] |
| Door seed 1 | 28 | 8.245[6.400,10.840] | 8.690[6.290,15.740] | +5.40% | [-7.40,+12.55] | [+2.75,+8.12] | 755.650[730.600,807.100] | 749.050[731.000,814.600] |
| Door seed 2 | 20 | 8.505[6.270,13.620] | 9.080[6.420,11.540] | +6.76% | [-4.08,+15.96] | [+6.10,+7.42] | 751.750[731.200,811.300] | 747.050[731.000,807.100] |
| NutAssemblySquare, bare Panda | 12 | 6.260[4.680,13.026] | 5.837[4.346,7.978] | -6.76% | [-14.68,+9.25] | [-10.96,-2.45] | 738.855[709.191,774.520] | 737.752[708.020,776.586] |
| Stack, Sawyer with Franka Hand | 4 | 5.880[5.039,6.006] | 5.220[4.567,5.916] | -11.23% | [-22.91,+5.22] | [-13.27,-9.15] | 853.383[807.547,859.879] | 836.289[825.719,850.254] |
| ToolHang, IIWA | 28 | 7.299[5.059,15.449] | 7.302[5.657,417.822] | +0.03% | [-9.17,+13.09] | [-1.83,+1.95] | 732.617[726.539,735.629] | 733.135[727.816,737.191] |
| Lift, Panda torque pause | 8 | 4.338[3.487,5.060] | 4.382[3.457,5.066] | +1.01% | [-14.38,+14.68] | [-2.62,+4.79] | 628.184[625.680,631.191] | 627.426[625.102,629.527] |
| Lift, PandaOmron | 24 | 7.288[5.293,14.105] | 8.116[5.164,10.538] | +11.36% | [+1.60,+21.08] | [+11.26,+11.46] | 1049.043[1030.930,1148.676] | 1070.098[1032.281,1143.410] |
| PickPlaceCan, Sawyer | 12 | 6.914[5.298,60.749] | 6.659[5.491,2970.374] | -3.68% | [-10.35,+8.65] | [-9.23,+2.71] | 923.186[898.887,992.340] | 951.447[902.559,1000.320] |
| TwoArmLift, two Pandas | 4 | 7.037[6.327,8.097] | 7.002[5.965,8.605] | -0.49% | [-5.85,+6.27] | [-0.90,+0.01] | 1021.793[995.988,1031.707] | 1043.781[1000.195,1093.430] |
| ToolHang, Panda | 20 | 7.744[5.697,19.909] | 7.981[6.319,3566.801] | +3.07% | [-9.10,+16.47] | [+1.94,+4.21] | 636.709[630.945,641.586] | 635.746[628.887,642.906] |
| Lift, Sawyer | 4 | 6.409[4.515,10.233] | 5.736[4.586,6.151] | -10.50% | [-39.89,+1.56] | [-16.46,-4.43] | 936.709[920.117,988.938] | 946.467[921.242,972.695] |
| Lift, randomized Panda | 28 | 6.132[4.443,16.881] | 6.337[4.120,13.268] | +3.35% | [-4.59,+10.51] | [+1.57,+5.16] | 770.260[739.395,824.781] | 758.818[736.176,833.648] |
| Wipe, Panda full physics | 8 | 5.478[4.241,9.436] | 5.553[4.475,7.934] | +1.37% | [-7.82,+4.89] | [-3.09,+4.89] | 706.609[690.445,725.352] | 709.014[693.418,767.008] |
| Lift, Panda live motor limits | 12 | 5.610[3.724,7.330] | 4.945[3.559,7.001] | -11.86% | [-19.13,+11.10] | [-17.27,-6.01] | 624.691[618.523,629.480] | 625.709[619.215,630.938] |

## correctness

### Live authority and the earlier restart

In public 500 Hz Lift actions with gravity disabled, the returned revision restored both signs from ±3 directly to almost ±12 N·m, about 4500 N·m/s. The final drive restores to ±4.999998 and then ±6.999996 N·m at 999.999 N·m/s. The initial drop to ±3 remains mandatory when every force in the old slew interval exceeds live authority. The wrist-only delta retains the restoration failure and the drive-only delta fixes it. [Signed before, after and isolated records](runs/extra-revision-2)

For the stock direct motor, the robot writer first bounds control by its live control interval. With force limiting enabled, applying the force clamp to both interval endpoints gives the achievable interval, including a singleton when the ranges are disjoint. The limiter clips the requested gravity-free command by the recommendation, clips by the slew interval centered on the last observed force less that step’s holding torque, adds current holding torque, then projects onto achievable force. It chooses admissible control that produces that force. When the slew and motor intervals intersect, the projection lies in both. When they are disjoint, the closest motor endpoint minimizes the unavoidable slew error. A disabled arm keeps its last control input and the engine can still clip its force. The actual force and holding torque at that step determine the next enabled projection.

The signed tests cover repeated control and force restoration, separate control and force clipping, disjoint ranges, unchanged disabled control and gravity off and on. The negative case uses full physics, where forward dynamics can recalculate force before the next action, and the positive case uses split stepping. [Focused logs and signed gravity probes](runs/extra-revision-2) · [Motor source](https://github.com/google-deepmind/mujoco/blob/3.9.0/src/engine/engine_forward.c)

The original seed 3 Lift replay disables the arm for one 10 Hz policy interval. J2 holds 68.993752 N·m through the pause. At reactivation its modeled external command goes from 89.170743 to 87.170745 N·m at 999.999 N·m/s and enters the recommended band on the following step at 85.170747 N·m. The continuous control is at 0.044843 N·m/s at the same step. The cumulative export reproduces the result. The drive-only and wrist-only variants also retain the pause correction, which was already present in the returned revision. [Pause and continuous runs](runs/extra-revision-2/resume) · [Checked return results](evidence/extra-revision-2/return-results.txt)

### Wrist moment support at fixed mass, center and axes

On the returned revision the [0.98, 1.02, 1.02] corner of the stock perturbation has a positive triangle margin, yet its expected concave quadratic is 0.000616180 below the minimum on the entire combined mesh hull. Seed 0 inertia-only DynamicsModder draw 3779 is below the same floor by 0.0000270271. A second saved corner violates the collision-only floor. Concavity makes a minimum over the hull attainable at a vertex, so a positive gap excludes every nonnegative mass distribution in the hull with those moments. [Reproduced separating quadratics](runs/extra-revision-2/before.wrist_bound.txt) · [Reproduced draw](runs/extra-revision-2/before.wrist_draw.json)

The fit holds the previous 0.6271432862 kg mass, link-local center [0.0128283526, −0.0042959401, 0.0957453911] m and compiled principal frame. Over the sampled support it minimizes the total absolute deviation from the prior nominal principal moments while requiring eight separate nonnegative mass distributions with shared mass and first moments. The points are collision hull vertices and samples from its sections and interior. The support is inset by eight float32 mesh epsilons toward the vertex mean to provide numerical clearance. The largest and smallest principal moments change by −8.38030 × 10⁻⁶ and −8.64682 × 10⁻⁶ kg·m². The middle principal moment is preserved. The new moments in compiled order are [0.0021021080136825058, 0.0020369033254066522, 0.00015108172950082898] kg·m². [Fit output](evidence/extra-revision-2/wrist-fit.txt)

For each axis let tᵢ = (fᵢ − 0.98) / 0.04 for a requested factor fᵢ. Multiply each corner witness by the product of tᵢ for its high axes and 1 − tᵢ for its low axes. These eight coefficients are nonnegative and sum to one. Their mixture keeps the mass, center and zero products of inertia in the fixed principal frame. Its three principal moments vary linearly with the three factors, so it realizes every point in the box. The compiled model’s nominal, eight corners and saved draw witnesses have a maximum normalized moment residual of 2.27 × 10⁻¹⁴ and their points lie at least 2.27 × 10⁻⁸ m inside the collision hull. The new corner and draw clear the saved polynomial floors. The corner mixture also reconstructs the exact stock draw. The certificate covers the modeled convex collision solid with fixed mass, center and axes. Its scope stops short of the actual internal material distribution, nonconvex CAD and independent changes to mass, center or orientation. [Corner masses and polynomial checks](evidence/extra-revision-2/wrist-witnesses.jsonl) · [Stock draw](evidence/extra-revision-2/wrist-draw.json)

### Hardware and replay

On 1,900 samples from the published bare-arm excitation, with the same identified friction, RMS torque error is 2.310796 N·m on the pin, 0.327559 on the returned revision and 0.327558 on this revision. Excitation prediction is sensitive to the attached-tool assumption. The separate quasistatic held-load check is 1.750306 → 0.470800 N·m and is numerically identical across the two revisions. Held-out relative joint mass-matrix RMS error against the published reference is 49.49% on the pin, 0.4691% on the returned revision and 0.4694% on this revision. Gravity error is numerically identical across revisions at 0.03057%. These checks validate the nominal joint dynamics against public data. The data do not uniquely identify the link tensors. [Compiled data and raw comparison](evidence/extra-revision-2/hardware.txt) · [Excitation logs](https://github.com/marcocognetti/FrankaEmikaPandaDynModel/tree/24d85ce4e648e2e894c832bfeee9b16711eb1a1a/matlab/data/Exciting_Traj/Trajectory_1/rbt_log) · [Held-load data](https://huggingface.co/datasets/frankzydou/NAD/tree/88838bce278e381a830a71af83e27dfbb1dac414/data/franka/lift_hold/test)

| Seed | Peak absolute J5 motor, pin → final (N·m) | Final latch, pin → final (rad) | Final hinge, pin → final (rad) |
|---|---:|---:|---:|
| 0 | 26.342 → 12.000 | 1.002810 → −0.000995 | 0.402647 → 0.008847 |
| 1 | 27.124 → 12.000 | 1.007700 → 0.021570 | 0.402614 → 0.005189 |
| 2 | 28.761 → 12.000 | 1.011904 → −0.003581 | 0.402584 → 0.009695 |

Across all seven arm joints the largest sampled absolute external-command rate is 999.999 N·m/s in each final replay. At the pin's 1 s seed 0 pose and velocity, J5 fluid torque goes from +15.05166 to −0.0000704 N·m and the raw OSC request from −26.3420 to −18.4016 N·m. At 4 s the seed 0 grip-site separation from the handle increases from 4.52 to 89.06 mm. The fixed arm contacts the handle earlier on this recording, briefly engages it, and closes away from the handle. Peak normal loads over the three seeds span 43.03–44.90 N before and 43.26–50.52 N after. Final rewards change from one to zero for all three unchanged action arrays.

Over the first second the reconstructed fluid work changes from −39.46 to −41.60 J across the three pinned recordings to −0.00269 to −0.00359 J for the fixed recordings. Peak full-run kinetic energy increases from 7.87–9.37 J to 11.14–13.58 J. The logged solver-warning count stays at zero, and the maximum recorded solver iterations go from nine to seven. The measured changes in motion, contacts and energy matter when transferring a policy. The replay tests its sensitivity and the corrected physical constraints. [Replay metrics](runs/extra-revision-2/metrics.json) · [Energy reconstruction](runs/extra-revision-2/work.txt)

Peak J7 speed during the first second increases from 1.62–2.04 to 3.03–3.28 rad/s, above the cited FER nominal motion limit of 2.61 rad/s. On final seed 2 the largest excursion beyond a modeled soft arm joint limit is 0.00252 rad. The torque checks pass, and motion limits remain a separate limitation for any hardware comparison. [Logged speeds and limit excursions](runs/extra-revision-2/work.txt) · [Previously checked motion specification](runs/extra-revision-2/previous-fix.md#correctness)

For attribution, apply each revision 2 delta independently on the returned tree. The drive-only Door run retains the returned seed 0 hash because its live bounds are static. The wrist-only run reproduces the final seed 0 hash. In the signed Lift event the drive-only export restores the rate and the wrist-only export still jumps at about 4,500 N·m/s. The returned wrist XML and the drive-only wrist XML have the same blob, so the saved geometric counterexamples also apply to the latter. The original evidence isolates the pad, remaining arm inertias, rated effort and slew changes from the pin on separate variants. [Original ablations](evidence/ablate.txt) · [Revision 2 export and replay checks](runs/extra-revision-2/resume/verify.txt) · [Signed isolation](evidence/extra-revision-2/return-results.txt)

The simulated rate claim covers enabled, feasible updates with the released engine and stock drives. The live-bound proof assumes the stock scalar direct motor mapping. The arm model gives no evidence about the physical firmware, its filters or friction control. No real-door trajectory or policy retraining was tested.

## interactions

The R01 base is empty and there are no earlier approved fixes for this case. The fix and cumulative diffs match the branch delta from the pin byte for byte. The cumulative export reproduces the final seed 0 state hash and key metrics, and the Lift transition reruns against it. [Package verification](runs/extra-revision-2/package.log) · [Export and replay checks](runs/extra-revision-2/replay.log)

## video

[Side-by-side clip](evidence/key.mp4) renders the R01 uncorrected seed 0 and the final seed 0 from their own saved logs. It uses the case's handle camera, 1.3–5.5 s window and 1.5× slowdown. The saved output decoded successfully with ffmpeg and contains 190 frames at 1280 × 480 and 30 fps. It is 647,792 bytes and the local evidence copy has the same SHA-256 as the render, `d6039637bdff7da63d400b1d1145673adb823cbd37bfb0c80d99180b434868d5`. [Render log](runs/extra-revision-2/video.log) · [Decode and digest](evidence/extra-revision-2/video-verify.txt)

```bash
N=pjl/fixes/door-F01/runs/extra-revision-2
MUJOCO_GL=egl PYOPENGL_PLATFORM=egl python3 -B sim/tools/video.py \
  pjl/cases/door-R01/runs/as_is "$N/B0" --out "$N/key.mp4" \
  --cam handle --t0 1.3 --t1 5.5 --slow 1.5 --labels "as is" "fixed"
python3 -B sim/tools/execution.py ffmpeg -v error -i "$N/key.mp4" -f null -
```

## balance

A force snapshot immediately after stepping preserves the actual history through later forward evaluations, including enabled updates, live limits and disabled intervals. One optional array per rate-limited simulation stores the snapshot and the controller reuses its arm history for the gravity subtraction. The projection remains scalar clamps in the compiled loop. The wrist optimization runs offline and the simulator loads the fitted moments from the Panda asset. Reusing the prior principal frame and fitting only its three moments limits changes to the identified model.

## pr_text

Correct Panda effort, restart slew and wrist mass properties

The Panda wrist could exceed its rated actuator effort in Door, and oversized body inertias amplified air drag. Use the rated Panda effort ranges, correct arm and Franka Hand model properties, and constrain gravity-free torque updates using actual force from the last physics step. The limiter tracks force through live control and force changes and disabled intervals. The new link 7 tensor keeps its mass, center and axes and has nonnegative mass witnesses in the collision hull at all eight stock inertia perturbation corners.

The 500 Hz Lift regression covers both signs and preserves the earlier 10 Hz pause fix. The revised nominal model agrees with published excitation and held-load data comparably to the previous fit. The same three Door actions respect the 12 N·m joint 5 cap and enabled slew bound. Those recordings lose the original grasp and no longer open the door.

The upstream suite completed with 268 passes and 61 skips. The signed Lift regressions exercise control and force bounds, including restoration after a mandatory drop, with both split and full physics. The earlier pause regression also passes.

```bash
python -m pytest tests/test_robots/test_panda.py \
  -k 'torque_rate_at_live_motor_limits or torque_rate_at_reenable'
```

## review_answers

1 | Verified both signed J5 restorations against the effective control and force intervals and the force sampled immediately after stepping. The drive-only export restores to ±4.999998 N·m, the wrist-only control reproduces the spike, and the original pause passes. | evidence/extra-revision-2/return-results.txt, runs/extra-revision-2/resume/prior-live-regressions.log and correctness.
2 | Reproduced the returned wrist counterexamples and verified all eight fixed-mass, fixed-center, fixed-axis corners in the final collision hull. The corner mixture reconstructs stock draw 3779, and the nominal hardware fit and the separate Door delta both pass their checks. | evidence/extra-revision-2/wrist-witnesses.jsonl, evidence/extra-revision-2/wrist-draw.json, evidence/extra-revision-2/hardware.txt and correctness.
