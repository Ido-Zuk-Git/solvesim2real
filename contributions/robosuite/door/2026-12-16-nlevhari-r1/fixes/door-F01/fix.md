# Fix door-F01

## case
door-R01, robosuite Panda with an ideal torque drive and the separately attachable Franka Hand.

- P1 | Give joints 1–4 their specified 87 N·m range and joint 5 its 12 N·m range. Keep 12 on joints 6–7.
- P2 | Bound the gravity-free external command and its rate at the actuator interface.
- P3 | Account for each fixed contact pad in its finger assembly.
- P4 | Correct link 7, flange, palm and finger mass properties.
- P5 | Correct moving links 1–6. The same bound also fails on link 0, which moves on mobile mounts.

P4a was dropped. The separate joint armatures, including 0.714286 kg·m² at joint 7, are unchanged.

> ACCEPT door-R01 | BASE no

I started at the pin with the empty `base.diff`. The replacement uses robot specifications, published dynamic identification and component data. I checked these against robot logs, intervened on each component separately and tested the combined result. No demo patch or door data went into the fit. Individual arm inertias are constrained estimates. The public data do not uniquely measure them.

## level
The MJCF assigns too much second moment to compact bodies. That distorts both the air loads and the mass matrix used in operational space control (OSC). The motor range then admits the resulting torque and robosuite passes abrupt changes to an ideal motor.

- engine | Inferring different inertias or saturating the torque inside MuJoCo would require knowledge of the specific hardware. Explicit [inertial properties](https://mujoco.readthedocs.io/en/3.9.0/XMLreference.html#body-inertial), the [motor shortcut](https://mujoco.readthedocs.io/en/3.9.0/XMLreference.html#actuator-motor) and [inertia-box drag](https://mujoco.readthedocs.io/en/3.9.0/computation/fluid.html) behave as documented. [The implementation](https://github.com/google-deepmind/mujoco/blob/3.9.0/src/engine/engine_passive.c#L965-L1021) and the fixed-state passive-force difference agree. Changing this behavior would also affect valid robots and objects. No engine branch, build or stand-in is needed.
- simulator core | Chosen for P2. Project the actual weight of the current subtree, apply the model's torque-command constraints at the shared arm output, then restore gravity and enforce the motor caps. This covers different policies, tools, bases and control frequencies. A single XML motor range cannot represent command history or remove the pose-dependent gravity term.
- model defaults | Chosen for P1 and P3–P5. Correct the physical effort and body data at the defining assets and put the rate specification on Panda. Other arms have no new rate constraint. Neither the air parameters nor inertia inference warrant a global change.
- special case | Editing Door's latch, gains, recorded approach or air would be feasible but would leave the wrong mass matrix, effort or both in other tasks. The pad-only and cap-only experiments below each leave distinct errors.

## patch
Branch `pjl/door-F01` in `pjl/fixes/runs/upstream`, commit b1e3662c2a2adbacbc7207adb690fbd1beb5a590, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c.
```diff
diff --git a/robosuite/controllers/composite/composite_controller.py b/robosuite/controllers/composite/composite_controller.py
index 423f368c..51174b14 100644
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
 
@@ -49,6 +51,7 @@ class CompositeController:
         self.arms = self.robot_model.arms
 
         self._applied_action_dict = {}
+        self._last_arm_command = {}
 
     def load_controller_config(
         self, part_controller_config, composite_controller_specific_config: Optional[Dict] = None
@@ -103,15 +106,54 @@ class CompositeController:
             controller.set_goal(action)
 
     def reset(self):
+        self._last_arm_command.clear()
         for part_name, controller in self.part_controllers.items():
             controller.reset_goal()
 
+    def _limit_arm_torque(self, arm, controller, torque):
+        """Limit the external command before restoring gravity for direct-drive motors."""
+        model, data = self.sim.model, self.sim.data
+        gravity = model.opt.gravity
+        if model.opt.disableflags & mujoco.mjtDisableBit.mjDSBL_GRAVITY:
+            gravity = np.zeros(3)
+
+        # Disabled arms hold their motor torque while gravity can change with pose.
+        # Track the applied command without calling the controller or writing ctrl.
+        enabled = torque is not None
+        if not enabled:
+            torque = data.qfrc_actuator[controller.qvel_index]
+        now = data.time
+        if arm not in self._last_arm_command or now < self._last_arm_command[arm][0]:
+            self._last_arm_command[arm] = now, np.zeros(len(torque))
+        previous_time, previous = self._last_arm_command[arm]
+        output = limit_arm_torques(
+            torque,
+            previous,
+            self.robot_model.arm_torque_rate_limit * min(now - previous_time, model.opt.timestep),
+            *controller.actuator_limits,
+            np.asarray(controller.joint_index),
+            gravity,
+            model.jnt_bodyid,
+            model.body_parentid,
+            model.body_mass,
+            data.xipos,
+            data.xanchor,
+            data.xaxis,
+            enabled,
+        )
+        self._last_arm_command[arm] = now, previous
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
+            if self.robot_model.arm_torque_rate_limit is not None and part_name in self.arms:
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
index 369cd416..37b1dfb2 100644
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
+                      <inertial pos="0.0128283526 -0.0042959401 0.0957453911" mass="0.6271432862" fullinertia="0.00184722253 0.00035082927 0.00210906839 -0.00056787386 -0.00000984227 0.00000248742"/>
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
 
diff --git a/robosuite/utils/control_utils.py b/robosuite/utils/control_utils.py
index 18cc0a6b..fe579432 100644
--- a/robosuite/utils/control_utils.py
+++ b/robosuite/utils/control_utils.py
@@ -4,6 +4,37 @@ import robosuite.utils.transform_utils as trans
 from robosuite.utils.numba import jit_decorator
 
 
+@jit_decorator
+def limit_arm_torques(
+    torque, previous, change, low, high, joints, gravity, body_id, parent, mass, com, anchor, axis, enabled
+):
+    """Limit gravity-free hinge commands and motor effort. Update the previous command in place."""
+    output = np.empty_like(previous)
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
+            lower = max(low[i], previous[i] - change)
+            upper = min(high[i], previous[i] + change)
+            command = min(max(torque[i] - holding, lower), upper)
+            output[i] = min(max(command + holding, low[i]), high[i])
+        else:
+            output[i] = torque[i]
+        previous[i] = output[i] - holding
+    return output
+
+
 @jit_decorator
 def nullspace_torques(mass_matrix, nullspace_matrix, initial_joint, joint_pos, joint_vel, joint_kp=10):
     """
diff --git a/tests/test_robots/test_panda.py b/tests/test_robots/test_panda.py
new file mode 100644
index 00000000..5a7e1af3
--- /dev/null
+++ b/tests/test_robots/test_panda.py
@@ -0,0 +1,88 @@
+"""Check the Panda's drive at physics frequency and its finger assembly after compilation."""
+
+import mujoco
+import numpy as np
+import pytest
+
+import robosuite as suite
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
`git clone -q sim/robosuite pjl/fixes/runs/upstream`, then `git -C pjl/fixes/runs/upstream remote set-url origin https://github.com/ARISE-Initiative/robosuite`, `git -C pjl/fixes/runs/upstream fetch origin master` and `git -C pjl/fixes/runs/upstream rev-parse FETCH_HEAD` returned 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. The head matched the pin at the initial fix. No rebase was needed. This return keeps the same base. The branch is local. `git -C sim/robosuite log -10 --oneline -- robosuite/models/assets/robots/panda robosuite/models/assets/grippers/panda_gripper.xml` shows asset-level corrections including `6245e9fb` for joint angle units.

GitHub searches across issues and PRs in `ARISE-Initiative/robosuite` and `google-deepmind/mujoco` used `Panda torque`, `Panda inertia`, `"torque rate"` and `"inertia" "drag"`. [robosuite #853](https://github.com/ARISE-Initiative/robosuite/issues/853) reports the tip loads and joint 5. [PR #855](https://github.com/ARISE-Initiative/robosuite/pull/855) addresses the pads with separate box inertias. This approach uses one identified finger per side, so applying both would double-count pads. Related discussions include [precision](https://github.com/ARISE-Initiative/robosuite/issues/239), [kinematics and force sensing](https://github.com/ARISE-Initiative/robosuite/issues/739), [Panda inertia](https://github.com/google-deepmind/mujoco/issues/1284), [inertia axes](https://github.com/google-deepmind/mujoco/issues/1851) and [actuation](https://github.com/google-deepmind/mujoco/issues/1805). I found no corresponding merged drive-rate or whole-arm correction.

## tests
Commands below use the workspace root, the scene interpreter and the workspace's serial execution wrapper. Run the setup commands only when recreating the respective directories. The scripts under `evidence/` contain the exact child commands and flags.

```bash
F=pjl/fixes/door-F01
R=$F/runs
E=$F/evidence
C=pjl/cases/door-R01
U=pjl/fixes/runs/upstream
RUN="python3 -B sim/tools/run.py"
CLONE="$RUN --clone"
VIDEO="python3 -B sim/tools/video.py"
PY="$($RUN --python)"
CAPRUN="python3 -B sim/tools/execution.py"
export TMPDIR="$PWD/$R/tmp" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
$CAPRUN "$PY" -m pip --disable-pip-version-check install --target "$R/deps" 'black==22.10.0' 'isort==5.13.2' flake8 --no-compile
$CAPRUN "$PY" -m pip --disable-pip-version-check install --no-deps --target "$R/deps" h5py mink==0.0.5 gymnasium daqp cloudpickle farama-notifications --no-compile
$CLONE "$R/pristine" --base "$C/base.diff"
bash "$E/tests.sh" pristine "$R/pristine"
python3 -B "$E/pytest_rss.py" "$R/pristine" > "$R/pre-rss.log" 2>&1
# Regression controls. The first submission is archived in runs/first.
for old in first/sim pristine; do
    TEST_PATH="$U/tests/test_robots/test_panda.py" python3 -B "$E/pytest_rss.py" "$R/$old" > "$R/$old.focus" 2>&1
done
bash "$E/check.sh" > "$R/return4.focus" 2>&1
STYLE_ONLY=1 bash "$E/tests.sh" after
python3 -B "$E/pytest_rss.py" "$U" > "$R/post-rss.log" 2>&1
```

I used `CONTRIBUTING.md`, `.pre-commit-config.yaml`, `pyproject.toml`, `.github/workflows/run-tests.yaml` and the upstream PR template. The suite runs with JIT disabled as in CI, using EGL here for offscreen tests. Scene runs use the normal compiled path. `PYTEST_ADDOPTS` keeps extra switches away from the upstream argument parser. All added dependencies live under `runs/deps`.

- The first full baseline attempts used an address-space cap. The first run produced 237 failures, 24 passes and 61 skips. A retry with allocator limits and a pristine checkout produced 167 failures, 94 passes and 61 skips. All 167 failures report a memory allocation error (`grep '^E ' "$R/pristine.pytest.1.log" | sort | uniq -c`). The complete runs below use the documented non-systemd mode through `pjl/capped.sh`, the same exclusive workspace slot and an additional 4,608 MiB resident-memory guard in `pytest_rss.py`. This permits MuJoCo's sparse virtual allocations. The unmodified suite completed at 3,770 MiB peak RSS.
- Before, 261 passed, 0 failed, 61 skipped. After, 265 passed, 0 failed, 61 skipped, peak RSS 3,844 MiB. See `runs/pre-rss.log` and `runs/post-rss.log`. The baseline is unchanged. The patched suite and style checks were rerun on the revised branch.
- The focused tests give 4 failures on the pin (`runs/pristine.focus`), 1 pass and 3 failures on the first submission (`runs/first/sim.focus`), and 4 passes on the revision (`runs/return4.focus`). The first submission fails the resume-rate assertion, the startup assertion after changing the mass and the worst-case triangle check. For the control, `git -C "$R/first/sim" diff --cached pjl-pinned` matches the first patch, also obtainable with `git -C "$U" diff 5ce6643f3092639d08f7b0f90ed1c6a84f50552c b257e0b5`.
- The compiled-inertia test checks the empty flange, finger assemblies, geometric bounds and every moving link's worst independent 2% principal-moment perturbation. The drive test runs with and without gravity, using independent zero-speed inverse dynamics at every physics step. It exercises startup, saturation on all joints, reversal, reset, holding during a skipped policy interval, reactivation and a deterministic 2% mass increase through DynamicsModder.
- CI's strict flake8 count is 0 before and after. Both advisory scans report 564. Black 22.10.0 and isort 5.13.2 flag only the pre-existing `robosuite/models/grippers/suction_gripper.py` on each side. None of the changed files are flagged by either formatter. `git -C "$U" diff --check 5ce6643f3092639d08f7b0f90ed1c6a84f50552c HEAD` is clean.

## generality
```bash
git -C sim/robosuite grep -nE 'Panda|panda_gripper.xml|panda/robot.xml' -- robosuite/models/robots robosuite/models/grippers robosuite/robots
git -C sim/robosuite grep -nE 'def run_controller|composite_controller.run_controller' -- robosuite/controllers/composite robosuite/robots
git -C sim/robosuite grep -nE 'gripper_types|Panda' -- robosuite/environments/manipulation/wipe.py
git -C sim/robosuite grep -n 'type(name' -- robosuite/utils/robot_composition_utils.py
git -C sim/robosuite grep -n 'diaginertia="0.01 0.01 0.01"' -- robosuite/models/assets/grippers
```

- The arm condition is the Panda robot model and its inherited definitions. `manipulators/panda_robot.py` loads one asset. `compositional.py` subclasses it for PandaOmron and PandaDexLH/RH. `create_composite_robot` derives from the selected model. Fixed, wheeled and legged control paths call the same composite output loop. It checks for a model rate specification and an arm part. A disabled arm skips the part controller and motor write but still records the held torque relative to gravity. The part controller supplies the actual joint indices and limits. This covers OSC, joint and IK outputs. A user directly writing MuJoCo `ctrl` bypasses robosuite's controller, so only the model changes and motor ranges apply there.
- The hand condition is loading the PandaGripperBase asset, including PandaGripper, on any arm. A Panda with no hand, another tool or Wipe's WipingGripper gets only the arm changes. A Sawyer with PandaGripper gets only the hand. No task name, object, trajectory, density test, policy choice or user switch selects the correction.
- RethinkGripper also contains 0.01 kg·m² tip entries. Its geometry and mass distribution require independent hardware evidence. It remains unchanged, including on the mobile Panda. That test isolates the arm and shows residual drag from using a different tool. The scope is the specified Panda and Franka Hand, without assigning Franka parameters to unrelated hardware.

`evidence/spread.py` runs Lift with PandaOmron and RethinkGripper (`mobile`), TwoArmLift with opposed Pandas (`pair`), NutAssemblySquare with a bare Panda (`bare`), Stack with Sawyer and PandaGripper (`hand`), PickPlaceCan with Sawyer (`other`), Lift with Sawyer (`sawyer`) and Lift with Panda (`varied`). The varied arm and hand use the standard 2% inertia and mass variation with NumPy seed 1 and a disabled arm at action index 10. Here independent zero-speed inverse dynamics supplies gravity at every step. The two default Sawyer configurations exercise neither asset. Each uses reset seed 0, random generator seed 9 and 64 actions, the first 48 sampled within ±0.4 and the action limits, followed by zero actions. Mobile mode stays in arm control. Input copies prevent the mobile controller's in-place coordinate transform from changing the input digest. Each pair has identical actions. I hash `mjSTATE_INTEGRATION` after every physics step. The table shows SHA-256 prefixes, the largest component of generalized velocity in native units and per-Panda quantities in arm order. Near-limit counts sum absolute gravity-free rates over 999 N·m/s. A is the pin and B the patch.

| Configuration | Side | Integration hash prefix | Contacts max | Max abs velocity | Tip kg each | Arm peak J5 | Peak rate | Near limit count | Peak air J5 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| bare | A | a48b392d5cd79108 | 56 | 11.57 | – | 65.4231 | 53955.7 | 2036 | 0.0358821 |
| bare | B | 275f320520bef319 | 56 | 11.57 | – | 12 | 999.999 | 4165 | 0.00521131 |
| hand | A | b3f22b03a95c54e1 | 9 | 0.8533 | 0.01 | – | – | – | – |
| hand | B | 3fea9127d6ab7a42 | 9 | 0.9724 | 0.0 | – | – | – | – |
| mobile | A | d631a01ddbb04bc9 | 4 | 1.399 | – | 76.7905 | 46301.9 | 926 | 6.24331 |
| mobile | B | 78d5068324242d19 | 4 | 1.642 | – | 12 | 999.999 | 2884 | 8.95086 |
| other | A | 07ed99216f74e66f | 17 | 77.76 | – | – | – | – | – |
| other | B | 07ed99216f74e66f | 17 | 77.76 | – | – | – | – | – |
| pair | A | ff924497e5bf415e | 20 | 1.556 | 0.01 | 69.7971, 76.5847 | 58851.4, 62348.3 | 1305, 1776 | 4.65715, 3.67515 |
| pair | B | 6500ce452eb34d65 | 20 | 2.022 | 0.0 | 12, 12 | 999.999, 999.999 | 2785, 3468 | 0.000308179, 0.000416575 |
| sawyer | A | c4f54c20055f284b | 5 | 1.144 | – | – | – | – | – |
| sawyer | B | c4f54c20055f284b | 5 | 1.144 | – | – | – | – | – |
| varied | A | 89f59b03ea96a97a | 4 | 1.687 | 0.009854989881658494, 0.010090399194140181 | 51.0264 | 49921.9 | 1280 | 3.61549 |
| varied | B | 3459aabc47bc33aa | 4 | 1.881 | 0.0 | 12 | 999.999 | 2848 | 0.000662541 |

Each scenario yielded one trajectory per side. The controls without Panda parts have bit-identical integration hashes across sides. All runs stayed finite, with zero warnings and final reward zero. These inputs stress the drive without targeting task success. Both arms in the paired run, the mobile Panda and the bare arm hit the rate limit and kept U and E inside the effort envelopes to numerical precision. The mobile Rethink combination retains substantial J5 air torque (6.24 → 8.95 N·m on different motions). The two corrected hands stay below 0.00042 N·m per arm. These results support auditing other tools separately.

For the combined randomized Lift replay, I also reconstructed the enabled and held samples separately. The same actions and complete integration hash are required in `varied.py`. During disabled steps 250–274 U stays exactly constant, while changing G takes J5's inferred E to 12.07131 N·m. With the arm enabled, peak absolute E on J5 is 12 N·m and all seven joints stay within the recommended magnitude to rounding precision. Throughout, U stays within the physical range. The maximum rate at reactivation is 999.999 N·m/s. See `evidence/varied.json` for both sets of peaks.

```bash
FIXROOT=$(python3 -B -c "import json;print(json.load(open('$R/fixed0/run.json'))['export'])")
MUJOCO_GL=disabled PYTHONPATH="$FIXROOT" CAP=6G $CAPRUN "$PY" "$E/varied.py" > "$E/varied.json"
```

## cost
**The revised branch stays within the 5% wall-time limit.** Across 23 interleaved Door pairs, median wall time is 6.060 → 6.250 s (+3.14%) and median peak RSS is 745.0 → 747.6 MiB (+0.35%). The largest individual recording change is +3.21% on Door1. Among the other 7 configurations the largest change is +1.88% on other. The full comparison uses 82 pairs.

```bash
python3 -B "$E/cost.py" 5 Door0 Door1 Door2 varied mobile pair bare hand other sawyer
python3 -B "$E/stability.py" --extend > "$R/return-extra.log"
python3 -B "$E/cost.py" 11 other sawyer
python3 -B "$E/cost.py" 9 pair varied
python3 -B "$E/stability.py" > "$E/stability.txt"
python3 -B "$E/report.py"
```

`cost.py` extends each sample to the requested count, running A then B in fresh processes, one at a time. Each Door A is `$RUN --no-log --base "$C/base.diff" --seed N --out DIR` and B adds `--diff "$F/fix.diff"`. I used every supported recording. `cases/door/run.py` accepts only 0, 1 and 2. The configured 10 distinct seeds are unavailable. Repeats measure timing noise, without creating new inputs. Other runs use `timed.py` on the absolute exports in `trial0` and `fixed0`, checked at import. The timer includes interpreter, imports, construction, reset, stepping, measurement and shutdown. Peak memory is child high-water RSS in MiB. The scripts retain each command, process output and `run.json` under `runs/cost/`. The table reports median [minimum–maximum] and 100 × (B median / A median − 1). Full hashes and force summaries are in `evidence/cost.json`.

| Task | Pairs | Wall s before | Wall s after | Δ wall | Peak MiB before | Peak MiB after | Δ peak |
|---|---:|---|---|---:|---|---|---:|
| Door pooled | 23 | 6.060 [5.73–6.99] | 6.250 [5.77–7.36] | +3.14% | 745.000 [736–782.2] | 747.600 [733.8–774.2] | +0.35% |
| Door0 | 9 | 5.800 [5.74–6.99] | 5.940 [5.77–7.25] | +2.41% | 741.800 [738.7–774.6] | 745.500 [733.8–759.8] | +0.50% |
| Door1 | 5 | 6.240 [6.05–6.71] | 6.440 [6.18–7.36] | +3.21% | 756.600 [736–782.2] | 750.700 [747–774.2] | -0.78% |
| Door2 | 9 | 6.110 [5.73–6.72] | 6.250 [5.99–7.33] | +2.29% | 745.000 [741.7–764.5] | 747.500 [741.4–759.6] | +0.34% |
| bare | 5 | 3.918 [3.883–4.006] | 3.970 [3.873–4.025] | +1.33% | 737.200 [734–760.3] | 727.600 [713.4–800.3] | -1.30% |
| hand | 5 | 4.013 [3.943–5.012] | 3.983 [3.869–4.575] | -0.75% | 837.600 [822.1–882.1] | 807.500 [802.4–847.1] | -3.59% |
| mobile | 9 | 4.921 [4.668–6.761] | 4.817 [4.631–6.346] | -2.11% | 1081.900 [1030.8–1112.4] | 1064.900 [1042.5–1169.3] | -1.57% |
| other | 11 | 4.360 [4.148–6.348] | 4.442 [4.18–6.761] | +1.88% | 918.800 [902.9–1009.9] | 964.000 [907.9–1035.2] | +4.92% |
| pair | 9 | 5.077 [4.904–7.68] | 5.043 [4.922–5.535] | -0.67% | 1061.500 [1031.4–1128] | 1042.100 [996.8–1110.2] | -1.83% |
| sawyer | 11 | 5.143 [4.139–9.259] | 4.806 [4.034–11.89] | -6.55% | 929.000 [917.9–998.1] | 929.200 [918–1044.4] | +0.02% |
| varied | 9 | 4.491 [4.188–6.333] | 4.455 [4.223–5.812] | -0.80% | 739.400 [737.8–767.1] | 773.500 [738.8–806.4] | +4.61% |

Each pair gives wall seconds / peak MiB before → after, in run order.

```text
Door0  6.99/739.4→7.25/749.1 5.8/739.3→5.86/741.7 5.77/755.4→5.89/733.8 5.85/756.7→6.48/745.5 6.55/738.7→6.71/741.7 5.79/764.8→5.77/759.8 6.06/741.8→6.21/747.6 5.77/739.1→5.92/752.4 5.74/774.6→5.94/743.5
Door1  6.14/743.8→6.44/753.6 6.62/758.7→7.36/750.7 6.05/756.6→6.18/747 6.24/782.2→6.42/748.9 6.71/736→6.44/774.2
Door2  6.72/744.9→6.91/759.6 6.43/743.8→6.47/742.2 6.36/747.1→6.5/744.8 6.41/743.9→6.25/750.1 5.73/764.5→7.33/741.4 5.8/759.8→6.15/745.1 6.11/746.9→5.99/757.4 5.84/745→6.05/758.3 5.92/741.7→6.14/747.5
bare  3.921/755.1→4.025/724.9 3.905/737.2→3.97/800.3 3.918/734.6→3.873/713.4 4.006/734→3.93/727.6 3.883/760.3→4/730.1
hand  5.012/822.1→4.575/807.5 4.375/882.1→4.022/802.4 4.013/837.6→3.914/805.4 3.943/836.7→3.983/814.7 3.964/865→3.869/847.1
mobile  6.761/1030.8→6.346/1042.5 4.801/1047.8→4.809/1064.9 4.844/1062.3→5.387/1069.3 4.928/1103.5→4.899/1053.8 5.196/1081.9→4.743/1045.5 4.921/1036.3→5.302/1169.3 5.063/1111.1→4.817/1096.2 4.671/1105.2→4.68/1146.3 4.668/1112.4→4.631/1048.5
other  4.32/907.9→4.37/1035.2 4.179/902.9→4.18/921.4 4.148/918.8→4.442/956.5 4.496/906.6→4.266/970.9 4.36/955.4→4.314/907.9 4.776/904.6→6.761/968.7 5.959/1009.9→4.895/989.2 4.291/963.6→4.298/1014.3 5.581/973.3→6.535/936.4 6.348/954.4→4.472/919.9 4.229/912.5→4.667/964
pair  5.031/1099.1→4.922/1106.6 4.904/1034.1→5.029/1110.2 4.918/1031.4→5/1085.7 5.077/1042.3→5.06/1042.1 4.918/1128→5.163/1027.1 7.68/1061.5→5.535/1036.8 5.23/1088.7→5.425/1019.5 5.115/1065.9→5.043/1043.3 5.316/1031.5→5.042/996.8
sawyer  5.983/929→4.204/925.8 4.145/985.7→4.064/972.1 5.31/920.5→4.268/1044.4 4.139/925.5→4.034/965.7 4.163/998.1→4.439/929.2 5.143/917.9→5.132/946.8 6.156/925.7→11.89/923.9 9.259/971.8→6.108/918 5.632/989.4→5.211/929.1 4.557/924.8→4.806/928.2 5.04/971.4→5.034/982.6
varied  4.491/737.8→4.507/746.7 4.188/743→4.223/806.4 6.333/738.1→4.455/758.1 4.51/739.4→5.812/738.8 5.274/737.9→4.251/779.9 4.275/767.1→4.29/765.9 4.253/758.1→4.494/786.7 4.578/739.4→4.482/795.7 4.191/752.4→4.351/773.5
```

The repeated no-log comparisons follow the logged verification runs, so both exports have populated Numba caches. The medians include process startup and cache loading. They do not measure a fresh installation's first JIT compilation. All outliers are retained. `stability.py` recalculates the wall change after omitting each pair in turn, and extends configurations sensitive to a single pair. I also extended the two unaffected controls and the `pair` and `varied` configurations to check peak memory. The reported medians use every pair. The median paired percentage on Door is +2.60%. The following sensitivity check comes from `evidence/stability.txt`.

```text
Door0       9 pairs   full +2.41%   drop one pair [+2.33, +4.38]%
Door1       5 pairs   full +3.21%   drop one pair [+0.00, +3.88]%
Door2       9 pairs   full +2.29%   drop one pair [-0.56, +4.90]%
varied      9 pairs   full -0.80%   drop one pair [-2.17, +1.95]%
mobile      9 pairs   full -2.11%   drop one pair [-2.26, -0.50]%
pair        9 pairs   full -0.67%   drop one pair [-1.05, -0.05]%
bare        5 pairs   full +1.33%   drop one pair [+0.78, +1.88]%
hand        5 pairs   full -0.75%   drop one pair [-5.39, -1.00]%
other      11 pairs   full +1.88%   drop one pair [-0.50, +2.70]%
sawyer     11 pairs   full -6.55%   drop one pair [-11.56, -3.37]%
```

Peak RSS ranges overlap on every configuration. For the unaffected controls, the median changes are +45.2 MiB on PickPlaceCan and +0.2 MiB on Lift, compared with baseline spreads of 107.0 and 80.2 MiB respectively. This comparison cannot resolve a difference smaller than that variability. The largest median increase among affected runs is +34.1 MiB (+4.61%) on randomized Lift, within the 67.6 MiB spread on the revised side. That probe also keeps a separate MuJoCo state on both sides to reconstruct gravity. The limiter itself requires no second state. The persistent drive state is one time and one vector per controlled arm. Disabled arms still need this history to resume from the actual last command. The limiter reads existing MuJoCo arrays and the Jacobian update uses one temporary six-row array. There is no extra dynamics pass, per-step model clone or rollout history. These timings resolve the specified median comparison on this host, without promising the same timing on a different machine.

## correctness
**Reproduction.** `package.sh` uses the branch diff from the pin, the scene clone command with `base.diff`, `git apply --index`, `git add -A` and the cached diffs against `pjl-base` and `pjl-pinned`. It verifies byte equality here. `replay.sh` runs the final patch on all recordings, audits the logs, runs the factor tests and makes the comparison video. For a fresh reproduction of the sources, compare the downloaded SHA-256s to `evidence/sources.txt` before using them. The fit only reads the reference models and measurements. `model.py` without `--write` emits the separate XML interventions.

```bash
python3 -B "$E/sources.py" > "$R/retrieved.txt"
cmp "$R/retrieved.txt" "$E/sources.txt"
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/spectrum.py" > "$E/spectrum.txt"
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/identify.py" > "$E/identify.txt"
python3 -B "$E/model.py"
bash "$E/package.sh"
$RUN --no-log --seed 0 --base "$C/base.diff" --out "$R/trial0"
bash "$E/replay.sh"
bash "$E/transitions.sh" > "$R/transitions.log" 2>&1
```

**Which torque is bounded.** [Franka's FER table and torque control requirements](https://frankarobotics.github.io/docs/robot_specifications.html) and [Panda effort data](https://github.com/frankarobotics/franka_ros/blob/develop/franka_description/robots/panda/joint_limits.yaml) give 87/12 N·m and a necessary command rate strictly below 1000 N·m/s. Magnitude is a recommendation in external torque mode. [RobotState](https://frankarobotics.github.io/libfranka/latest/structfranka_1_1RobotState.html) distinguishes measured torque from gravity-free desired torque. I model a bounded ideal drive. I make no claim of a hard transducer ceiling.

With one unit-gain, unit-gear motor per hinge, U is applied actuator torque. G is the holding torque at zero velocity. E = U − G represents the ideal gravity-free external command. Its rate excludes gravity, retains velocity-dependent terms and does not include unmodeled internal friction compensation. At a hinge, G is the projection of g × Σ mᵢ(xᵢ − anchor) on the world joint axis, with each descendant's live mass and world center `xipos`, including the hinge body itself. MuJoCo's [depth-first tree order](https://mujoco.readthedocs.io/en/3.9.0/overview.html#tree) means the first later body with parent index below the hinge body ends this sum. `DynamicsModder.mod_mass` edits `body_mass` and `update` calls forward dynamics. The old projector used a compiled mass to weight the lever. [mj_comPos](https://github.com/google-deepmind/mujoco/blob/3.9.0/src/engine/engine_core_smooth.c#L232-L262) normalizes live moments by that compiled quantity even when it is stale. The direct sum avoids that dependence without changing the modder or the dynamics of unrelated arms. Using all of `qfrc_bias` instead would subtract Coriolis and centrifugal terms as well. At reset or time rewind an enabled arm starts with E = 0. At subsequent updates, the code bounds E by the nominal range and the previous applied E ± 999.999 N·m/s times the smaller of elapsed simulation time and one physics step. The latter prevents a gap from accumulating several steps of allowed change. During a disabled interval the robot holds U. The composite controller observes `qfrc_actuator` on the arm degrees of freedom and updates the previous E using each step's G. This leaves the held motors untouched. It restores G, saturates U at the physical effort and stores U − G. [libfranka's kMaxTorqueRate and kLimitEps](https://github.com/frankarobotics/libfranka/blob/main/include/franka/rate_limiting.h#L21-L42) supply that margin. This accounts for the simulator timestep and moving bases. A discontinuous gravity change or a tool too heavy to support can make these constraints infeasible together. Motor saturation takes precedence in that situation. Motor saturation never forced a rate violation in the revised tests. Endpoint equality at 12 is possible, so this does not guarantee the strict interior of the recommended magnitude band.

**Review reproductions.** The transition tests compare the archived first export (`runs/first/fixed0/run.json`, commit b257e0b5, patch in `runs/first/fix.diff`) with the revised export (`runs/fixed0/run.json`). `transitions.py` and `perturb.py` reproduce the reviewer’s Lift tests and add a second mass change and an analytic bound. `transitions.json` contains both sides and `transitions.txt` summarizes them. Each control uses the same action digest. The torque check uses joint actuator forces and a separate zero-velocity MuJoCo state at the step-start pose. All rates below are across consecutive applied commands, including disabled steps.

| Lift probe | Peak initial abs E, N·m, first → revised | Peak rate, N·m/s, first → revised | Joint intervals ≥ 1000, first → revised |
|---|---:|---:|---:|
| Uninterrupted | < 3 × 10⁻¹⁴ on both | 999.999 → 999.999 | 0 → 0 |
| Pause for second policy action | < 3 × 10⁻¹⁴ on both | 25999.974 → 999.999 | 7 → 0 |
| Mass draw before action | 0.207125 → < 4 × 10⁻¹⁵ | 1000.0893 → 999.999 | 70 → 0 |
| Same masses, refresh constants | < 2 × 10⁻¹⁴ on both | 999.999 → 999.999 | 0 → 0 |
| Mass draws at startup and action index 4 | 0.207125 → < 4 × 10⁻¹⁵ | 1000.0930 → 999.999 | 65 → 0 |

- At 0.100 s J3's change fell from 51.999948 to 1.999998 N·m. `hold.py` separately pauses an already moving arm for 25 physics steps, then reverses it. With the pause starting at step 5 or 35, U stays unchanged through the pause and all seven joints resume with a 1.999998 N·m change. In the second test the gravity term moves by up to 2.765 N·m, enough for a stale E to matter even with a one-step cap. `hold.txt` shows zero rate violations and zero warnings. While the controller is disabled, the motor retains its previous torque. The inferred E can therefore drift outside the recommended band (up to 0.01252 N·m beyond it in the second test, and 0.07131 N·m in the separate randomized run under generality). Enforcing that recommendation during a hold would require writing to disabled actuators. All enabled samples in these tests stayed within the band to rounding precision.
- The old projection errs by up to 0.23897 N·m during the second mass variation. Direct moments agree with independent zero-speed gravity within 3 × 10⁻¹⁴ N·m on all revised probes. The control refreshes constants with `mj_setConst` only for comparison. The patch does not call it.
- On the same 100 wrist draws the invalid count falls from 47 to 0. The minimum sampled margin rises from −7.4175 × 10⁻⁵ to +1.5429 × 10⁻⁵ kg·m². The analytic minimum for the compiled revision is +1.1623 × 10⁻⁹ kg·m² over the whole default range. Larger custom perturbations are outside this guarantee. The fit method below leaves the distribution of draws unchanged.

**How the masses and moments were obtained.**

- [Franka maintainers' guidance on FER inertias](https://github.com/frankarobotics/franka_description/issues/23) recommends the [FR3 model](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/robots/fr3/inertials.yaml) for simulation. I used its link masses and full fixed-base data. The FER and FR3 kinematics files match byte for byte. `spectrum.txt` gives −0.001101 kg·m² for the FER link 4 triangle margin. Even the FR3 entries cannot all be copied literally into this asset. Link 7's listed z center is −0.01616 m while the local collision hull spans +0.05199 to +0.10684 m. Link 2's x variance would be 0.00765 m² against a box maximum of 0.00303 (`identify.txt`).
- [Gaz et al., sections II, IV and VI](https://iris.uniroma1.it/bitstream/11573/1356777/2/Gaz_Postprint_Dynamic-Identification_2019.pdf) give a Panda identification based on interface dynamics with link and motor effects separated. The [published parameters](https://github.com/frankarobotics/franka_ros/blob/develop/franka_description/robots/common/inertial.yaml) carry an explicit disclaimer. They are useful for observable dynamics, but link 1 alone implies a 1.301 m equivalent side. Instead of adopting arbitrary unobservable moments, I matched the predicted joint mass matrices M and holding torques G while requiring physically realizable bodies.
- `identify.py` uses 128 scrambled Sobol poses within the [FER ranges](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/robots/fer/joint_limits.yaml), seed 0. Each link's support consists of collision-hull extremes in the directions from {−1,0,1}³, their midpoints to the mean hull vertex and that mean. A unit mass at a point contributes JᵀJ and 9.81 times the vertical row of its linear Jacobian. Solve for nonnegative weights with each total mass fixed, minimizing the sum of squared Frobenius residuals for M and G, each divided by its target's squared norm, plus 10⁻⁶ times squared weight norm to resolve poorly identified directions. Recover central moments by translation. Of the moving links, only the wrist needs a further constraint for the independent variations in `robosuite/utils/mjmod.py` (`DynamicsModder.__init__` and `randomize`).
- For principal moments a ≤ b ≤ c, the smallest possible triangle margin is 0.98(a + b) − 1.02c = 0.98 tr(I) − 2c. This covers all axis orderings after perturbation because the worst candidate on the original axes is the largest original moment. For link 7, the first fit passed only the nominal inequality. `robust_tensor` minimizes squared Frobenius change of I over the same nonnegative point masses, retaining the mass and first moments. For fixed center each tensor is linear in the weights. For a violating maximum eigenvector q, add the linear constraint 0.98 tr(I) − 2 qᵀIq ≥ 2 × 10⁻⁹ kg·m² and solve again. The extra margin covers XML rounding. The small weight regularizer in the quadratic objective (10⁻¹⁴ on the Hessian diagonal) resolves null directions. Eight cuts give a change of 0.00027307 kg·m² in Frobenius norm. First moments agree within 3 × 10⁻¹⁴ and nonnegativity holds to 10⁻¹² kg (`identify.txt`). Only the six link 7 tensor entries change relative to the reviewed XML (`git -C "$U" diff b257e0b5 HEAD -- robosuite/models/assets`). This is an offline identification constrained by measured dynamics and geometry. Unobservable material distribution, including motion of the base, remains uncertain.
- The [Hand inertias](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/end_effectors/franka_hand/inertials.yaml) and [finger assembly frames](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/end_effectors/common/franka_hand.xacro) supply a 0.6544 kg palm and two 0.0291 kg sliders with the rubber tips included in each rigid finger. Rotate the palm data +90° about z with this asset's mesh and mirror the right finger by the specified 180° rotation. Leave the original slide origins at 52.4 mm, versus 58.4 mm in that description, preserving contact and kinematic geometry. Child pad contact boxes have zero separate moments and mass. Explicit zeros prevent automatic inertia inference from the boxes. The bare flange is a frame, with link 7 and the mounted tool already counted. There is no independent measured pad mass to justify another split. The component total of 0.7126 kg differs from the [Hand manual's nominal 0.73 kg](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf?hsLang=en#page=22). I used the internally consistent component set without a guessed residual payload.
- `hardware.py` verifies masses, centers and rotated full tensors after MJCF compilation, as well as zero extra flange and tip mass. The arm including base totals 17.891401 kg. On 1,024 different Sobol poses, seed 1, the compiled bare moving links excluding armature give relative RMS errors versus the identification of 0.469% for M and 0.031% for G, down from 49.49% and 16.58%. Direct FR3 substitution gives 5.13% and 3.10% for those targets (`identify.txt`). Before reserving the perturbation margin, the same pose errors were 0.465% and 0.031% (`identify.txt`, nominal). This checks fidelity to the identification on withheld poses. The following checks use actual torques.

**Hardware cross-checks.** `evidence/hardware.txt` reports joint-wise results and every trial. For [the authors' excitation recording](https://github.com/marcocognetti/FrankaEmikaPandaDynModel/tree/24d85ce4e648e2e894c832bfeee9b16711eb1a1a/matlab/data/Exciting_Traj/Trajectory_1/rbt_log), I interpolated at 1 ms, filtered positions, speeds and measured torques at 1 Hz, differentiated speed, trimmed 1 s at each end and took every tenth sample. At 1,900 samples the bare link-side inverse dynamics RMSE falls from 2.334 to 0.445 N·m. Adding the same [identified friction](https://github.com/marcocognetti/FrankaEmikaPandaDynModel/blob/24d85ce4e648e2e894c832bfeee9b16711eb1a1a/matlab/dyn_model_panda/get_FrictionTorque.m) to both estimates gives 2.311 to 0.328 N·m. Treating the hand as attached instead gives 1.909 to 1.608 N·m with friction. I report both because mounting is uncertain. This is data from the identification project. `mj_rne` is checked against the generalized mass matrix minus separate armature, times acceleration, plus bias.

For a separate check I used the [NAD Franka lift-and-hold test data](https://huggingface.co/datasets/frankzydou/NAD/tree/88838bce278e381a830a71af83e27dfbb1dac414/data/franka/lift_hold/test) for 200–600 g loads. The force label persists through approach and release. An initial calculation applying it throughout misclassified unloaded samples. The check now requires all joint speeds under 0.01 rad/s and separates fully open samples from closed trials with width signal below 0.5 and grip height at least 5 cm above the initial height. Gravity plus the labeled downward force at the grip site gives held RMSE 1.750 → 0.471 N·m. Open-hand gravity alone gives 1.292 → 0.287 N·m. Aggregate errors improved on every load. Some individual axes still have larger errors, for instance held joint 3 at 0.284 → 0.465 N·m. The payload lever arm, quasi-static selection and friction are sources of uncertainty. These comparisons do not validate door opening on hardware.

**Replay and individual interventions.** `measure.py` imports the case measurement code, groups massless frames with their parent and checks each integration-state hash, the 25-fold action repeats and the actual step-start forces. Static inverse dynamics independently recovers G at every logged pose. `metrics.json` holds full vectors, time digests, contacts, constraints, sampled force balances, speeds, accelerations, power, energy and warnings. `diagnostics.py` reads those results and `ablate.json`.

The inertia bound follows from tr(I) = 2m times the sum of coordinate variances, each at most range²/4. Before correction, trace / bound was 5.64 for the base, 4.09–6.64 for links 1–6, 17.43 for link 7, 17.07 for palm plus flange, 123.88 for each slider and 10,416.67 per pad. Each equivalent air-box side of a pad was 2.449 m. After correction all centers lie inside their geometry boxes and the largest ratio is 0.555 or less. At the identical 1 s state from the original replay the joint 5 fluid torque changes from +15.05166 to −0.00007040 N·m. The corresponding unsaturated OSC request changes from −26.342 to −18.402 N·m. The remaining request exceeds 12, so correcting the bodies alone cannot replace the actuator limits.

`ablate.py` compiles isolated asset changes in memory at the exported simulator's XML reader, activates the gravity-free command limiter alone for the drive intervention and runs the untouched seed 0 episode. It asserts that the unmodified and complete endpoints match the independent replay hashes. Each individual row starts from the original. Shoulder denotes joints 1–4, tip removes both extra pad inertias, finger replaces both sliders, wrist replaces link 7, proximal replaces links 1–6, bodies includes all inertias and model adds the effort ranges. Intermediate rows are causal probes and may omit or double-count mass. M55 and M77 are generalized inertia in kg·m², including unchanged armature, evaluated along with raw and air torque at that same frozen pose and velocity. The peak and hinge columns come from actual rollouts. Torques are in N·m, rates in N·m/s, angles in rad and speeds in rad/s. All original over-limit joint 5 steps preceded contact. Rate counts sum individual joint intervals. Gap is the grip-site to handle-center distance. Power is the range over individual actuators and net work sums their final cumulative work.

| Replay | Peak U₅ | U₅ > limit, steps | Peak abs E₅ | Peak rate J5 | Peak rate all | Steps over rate, summed | Peak abs air₅ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| as_is | 26.342 | 540 | 25.21121 | 7100.2918 | 8320.1885 | 376 | 16.585 |
| fixed0 | 12.0 | 0 | 11.79115 | 999.999 | 999.999 | 0 | 0.00016379 |
| base1 | 27.1243 | 537 | 26.26531 | 7002.3388 | 8572.6802 | 376 | 17.492 |
| fixed1 | 12.0 | 0 | 12.0 | 999.999 | 999.999 | 0 | 0.00018433 |
| base2 | 28.7606 | 541 | 28.72276 | 6780.2465 | 10994.464 | 389 | 18.29 |
| fixed2 | 12.0 | 0 | 12.0 | 999.999 | 999.999 | 0 | 0.00021797 |

| Replay | First touch s | Gap at 3.5 s, mm | Final hinge | Max hinge | Final latch | Reward | Peak J6 speed | Peak J7 speed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| as_is | 3.716 | 5.16 | 0.402647 | 0.402969 | 1.00281 | 1.0 | 2.459 | 1.618 |
| fixed0 | 1.812 | 104.69 | 0.008934 | 0.008934 | -0.001275 | 0.0 | 2.896 | 3.03 |
| base1 | 3.716 | 5.31 | 0.402614 | 0.402962 | 1.0077 | 1.0 | 2.495 | 1.804 |
| fixed1 | 2.16 | 100.7 | 0.00641 | 0.00641 | 0.023144 | 0.0 | 2.955 | 3.11 |
| base2 | 3.716 | 5.56 | 0.402584 | 0.402899 | 1.011904 | 1.0 | 2.485 | 2.044 |
| fixed2 | 2.508 | 86.22 | 0.009714 | 0.009714 | -0.00358 | 0.0 | 2.939 | 3.282 |

| Replay | K max, J | Mechanical, J | Net work, J | Drive power, W | Contacts max | Max overlap, mm | Handle normal max, N | Iterations max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| as_is | 7.866 | 209.4 to 230.34 | 63.16 | -26.47 to 37.24 | 9 | 0.487 | 43.03 | 9 |
| fixed0 | 11.141 | 206.97 to 248.09 | -24.72 | -66.44 to 65.39 | 6 | 0.775 | 43.26 | 7 |
| base1 | 8.367 | 209.14 to 230.62 | 64.46 | -29.34 to 39.78 | 9 | 0.481 | 44.9 | 9 |
| fixed1 | 11.925 | 204.16 to 248.26 | -27.67 | -71.36 to 66.09 | 5 | 0.75 | 50.52 | 7 |
| base2 | 9.366 | 208.85 to 230.86 | 65.71 | -34.47 to 44.99 | 9 | 0.477 | 43.97 | 9 |
| fixed2 | 13.583 | 199.82 to 248.56 | -31.51 | -80.43 to 66.05 | 6 | 0.941 | 48.63 | 7 |

| Seed 0 change | M55 | M77 | Raw J5 | Air J5 | Replay peak abs U₅ | Final hinge | Peak J7 speed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 1.573181 | 0.914641 | -26.342 | 15.0516597 | 26.342 | 0.40264746 | 1.6176 |
| all | 1.049872 | 0.71852 | -18.40153 | -7.04e-05 | 12.0 | 0.00893396 | 3.0305 |
| shoulder | 1.573181 | 0.914641 | -26.342 | 15.0516597 | 26.342 | 0.40264746 | 1.6176 |
| joint5 | 1.573181 | 0.914641 | -26.342 | 15.0516597 | 12.0 | 5.9e-07 | 2.1868 |
| tip | 1.552093 | 0.894596 | -26.26218 | 0.3250319 | 15.96487 | 0.00592654 | 3.0679 |
| finger | 1.546414 | 0.904509 | -25.94704 | 15.0038084 | 26.2306 | 0.40262192 | 1.6294 |
| palm | 1.480997 | 0.846474 | -26.06534 | 14.839617 | 27.3279 | 0.06105915 | 1.7154 |
| flange | 1.514702 | 0.864641 | -25.65328 | 15.0303046 | 26.67868 | 0.23007774 | 1.6863 |
| wrist | 1.528556 | 0.866865 | -26.30032 | 15.0396699 | 27.08855 | 0.33811992 | 1.6807 |
| proximal | 1.293016 | 0.914641 | -19.9323 | 15.0197964 | 22.97015 | 0.1112959 | 1.6183 |
| base | 1.573181 | 0.914641 | -26.342 | 15.0516597 | 26.342 | 0.40264746 | 1.6176 |
| drive | 1.573181 | 0.914641 | -26.342 | 15.0516597 | 24.46593 | 0.40245975 | 1.641 |
| link1 | 1.573181 | 0.914641 | -26.19946 | 15.0516597 | 26.28941 | 0.40263836 | 1.6164 |
| link2 | 1.573181 | 0.914641 | -26.17743 | 15.0516597 | 26.2129 | 0.40263969 | 1.6152 |
| link3 | 1.573181 | 0.914641 | -25.79942 | 15.0516597 | 25.93563 | 0.40249096 | 1.6008 |
| link4 | 1.573181 | 0.914641 | -25.85136 | 15.0516597 | 25.96051 | 0.40249763 | 1.6049 |
| link5 | 1.384789 | 0.914641 | -22.52789 | 15.028529 | 24.61241 | 0.40259336 | 1.639 |
| link6 | 1.481409 | 0.914641 | -25.01074 | 15.0429271 | 25.58912 | 0.40271365 | 1.6219 |
| bodies | 1.049872 | 0.71852 | -18.40153 | -7.04e-05 | 13.81553 | 0.01324836 | 3.0839 |
| model | 1.049872 | 0.71852 | -18.40153 | -7.04e-05 | 12.0 | 0.01321694 | 3.0839 |

**What changed in motion.** At 1 s on seed 0 the actual replay motor torque is +2.855 N·m after correction. That differs from the frozen-state request because the arm has already moved differently. At steps 574→575 the J5 command change falls from −14.20058 to −1.999998 N·m. The reconstructed applied torque equals the recorded control, and re-forwarding each logged state reproduces passive, bias and actuator forces exactly. Projected gravity and independent inverse dynamics agree within 5 × 10⁻¹⁴ N·m. No solver warning occurred, including the isolated tests. In each 10 s replay the corrected approach touches earlier and leaves a large grip-to-handle gap by 3.5 s. All final hinge angles are below Door's 0.3 rad threshold. The recordings used the former dynamics. They do not show what a retuned policy or a physical arm would do.

**Energy and limits.** `MUJOCO_GL=disabled $CAPRUN "$PY" "$E/work.py" > "$E/work.txt"` integrates step-start generalized forces against actual displacement. Over the first second, before contact, fluid work changes from a loss of 39.46–41.60 J across the original seeds to a loss of 0.00269–0.00359 J corrected. Instantaneous fluid power stays nonpositive within 10⁻¹⁰ W. The fixed arm reaches higher kinetic energy but loses 4.72–5.69 J of total mechanical energy in that interval. The absolute discrete balance residual stays below 0.285 J. Over the full episode negative drive work accompanies the falling gravitational potential. `metrics.json` uses the logger's velocity-based work sum, while `work.py` uses displacements. The two quadratures need not coincide.

Removing the spurious braking exposes a limitation. Wrist speeds exceed the [FER nominal motion limits](https://frankarobotics.github.io/docs/robot_specifications.html) of 2.61 rad/s for 0.216–0.304 s on J6 and 0.388–0.490 s on J7. All peaks occur before contact. The pad-only test already gives 3.068 rad/s on J7. On seed 2 the soft joint 2 upper limit is exceeded by 0.00253 rad. These recorded actions would be unsuitable as hardware reference motions. The torque-control requirements specify a command-rate condition distinct from motion-generator constraints. The simulator still has no firmware speed governor. Adding a speed clamp or guessing additional damping would change the accepted physical problem and could hide that limitation.

`interface.py` checks the first command (maximum absolute value below 3 × 10⁻¹⁴ N·m), the nominal envelope (rounding residual below 8 × 10⁻¹⁵ N·m) and a linear midpoint reconstruction at 1 kHz. Every reconstructed backward difference stays below 1000 N·m/s. This establishes a feasible interpolation of the 2 ms endpoints. Holding each value for 2 ms and then jumping to the next at 1 kHz would not ensure it. An illustrative [100 Hz filter](https://github.com/frankarobotics/libfranka/blob/main/src/lowpass_filter.cpp) followed by [rate limiting](https://github.com/frankarobotics/libfranka/blob/main/src/control_loop.cpp) shifts the command by up to 1.592 N·m. Adding modeled gravity and identified friction on the same motion gives a hypothetical J5 peak of 12.3725 N·m on seed 2 (`interface.txt`). This is a sensitivity check, separate from simulated motor output. [Real-time signal handling](https://frankarobotics.github.io/docs/doc/libfranka/docs/overview.html) and the internal friction law are outside this ideal-drive model.

`python3 -B "$E/verify.py"` checks the source digests, branch, patch bytes, compilation geometry, control and force errors, state hashes including the cumulative run, and artifact size. See `evidence/verify.txt`.

## interactions
`pjl/history.md (not included)` contains no earlier approved corrections. The starting patch is empty. `bash "$E/package.sh"` checks the local branch delta against `fix.diff` and `current.diff` byte for byte. `$RUN --base "$F/current.diff" --seed 0 --out "$R/current"` in `replay.sh` and the same force reconstruction give 12 N·m peak J5, 999.999 N·m/s peak command rate, −0.00007040 N·m at the common air-load state, final hinge 0.008934 rad and integration hash `6b322a0bd59f2566caba5e319ae8b26eee30be14a81981fcd7b890477509557f`, identical to `fixed0`.

## video
```bash
$VIDEO "$C/runs/as_is" "$R/fixed0" --out "$E/key.mp4" --cam handle --t0 1.3 --t1 5.5 --slow 1.5 --labels "as is" "fixed"
wc -c "$E/key.mp4"
$CAPRUN ffmpeg -v error -i "$E/key.mp4" -f null -
```

`evidence/key.mp4` is 648,627 bytes, 190 frames, 1280 × 480 at 30 fps, decoded without error. Both views use seed 0, handle camera, 1.3–5.5 s at 1.5× slow motion. The right side uses the real branch patch.

## balance
The MJCF holds constant model data. Geometry, collision and friction parameters, global fluid settings, task thresholds, policy and timestep are untouched. Fixing only the pads leaves 0.325 N·m at the common state, fixing only the joint 5 range leaves 15.052 N·m, and adding only the command limiter leaves a replay peak of 24.466 N·m. The per-link tests distinguish effects on the controller from the tip-dominated passive torque. The base has negligible effect bolted down, but fails the same support bound and is carried by mobile robots. The effort test deliberately drives through the shoulder range that Door does not reach.

There is no new user knob. A model-level rate and the arm-part check are necessary to avoid limiting unrelated actuators. A previous time and applied command per arm support start, reset, rewind and resumption. A held motor needs an updated gravity subtraction whenever the pose moves. The disabled path only observes the applied torque. The live mass sum removes the need for a global recomputation of model constants. The gravity-disabled path respects MuJoCo's setting and the regression covers it. The offline hull fit introduces no runtime solver or data dependency. The first vectorized Python implementation took a pooled 7.115 s against 6.375 s for the pin on the same 12 Door pairs (`runs/pilot/cost`). I fused the small vector operations into the existing `jit_decorator` path. With `MUJOCO_GL=disabled PYTHONPATH=EXPORT $CAPRUN "$PY" "$E/profile_run.py"`, `_limit_arm_torque` accounted for 0.580 s in `runs/fixed0.prof` and 0.316 s in `runs/compiled.prof` over 5,000 calls. These are instrumented diagnostics under varying machine load. That compiled version still measured +6.90%, +5.30% and +8.44% on individual Door recordings across 9 pairs each, even though its pooled result was +2.81% (`runs/compiled/evidence/cost.md`). The arm reference update took 0.662 s in that profile. It obtained four Jacobians because each site velocity queried the same Jacobian as the corresponding controlled columns. I replaced the duplicated single- and multiple-site paths with one `mj_jacSite` call producing both halves. Velocities still use all degrees of freedom, including base motion. To check that optimization, I ran the following on the final export.

```bash
FIXROOT=$(python3 -B -c "import json;print(json.load(open('$R/fixed0/run.json'))['export'])")
MUJOCO_GL=disabled PYTHONPATH="$FIXROOT" $CAPRUN "$PY" "$E/reference.py" > "$E/reference.txt"
MUJOCO_GL=disabled PYTHONPATH="$FIXROOT" $CAPRUN "$PY" "$E/profile_run.py" > "$R/final.prof"
```

At 101 logged states every reference field matches the pin byte for byte with both one and two reference sites. Five interleaved measurements of 5,000 single-site calls give medians of 0.155 → 0.067 s (`reference.txt`). In `runs/final.prof` the revised limiter takes 0.197 s across 5,000 calls and the episode hash agrees with the logged fixed replay. These profiles illustrate where time goes. The full interleaved runs above determine cost. There is no cheaper setting to select for the fixed hardware limits.

## pr_text
Correct Panda arm effort, torque-command slew and Franka Hand inertia

### What this does

In a latched Door replay the Panda applied 26.34 N·m at joint 5 before contact. A pad weighing 10 g had the rotational inertia of a 2.45 m cube at that mass. MuJoCo used those dimensions for drag. At the same pose and velocity, correcting the assembly reduces the joint 5 air torque from 15.05 N·m to less than 0.0001 N·m. Related to [#853](https://github.com/ARISE-Initiative/robosuite/issues/853) and overlaps [#855](https://github.com/ARISE-Initiative/robosuite/pull/855).

- Set the Panda motors to the [specified effort ranges](https://github.com/frankarobotics/franka_ros/blob/develop/franka_description/robots/panda/joint_limits.yaml). Bound the change in the gravity-free arm command using [libfranka's rate](https://github.com/frankarobotics/libfranka/blob/main/include/franka/rate_limiting.h#L21-L42) and at most one simulation step of elapsed time. Track held motor torque during disabled steps so re-enabling an arm cannot accumulate a larger allowance. Compute gravity from current body masses and positions, including after domain randomization. Keep the ideal motor saturated after gravity is restored. This approximates [external torque control](https://frankarobotics.github.io/docs/robot_specifications.html), without simulating the firmware, its filters or a speed governor.
- Use [Franka Hand component data](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/end_effectors/franka_hand/inertials.yaml) in the mesh frames. Count each finger and pad once. Keep the contact boxes and remove the extra load on the empty mounting frame.
- Use [manufacturer-recommended link masses](https://github.com/frankarobotics/franka_description/issues/23) and fit the moving links to [published Panda dynamics](https://github.com/frankarobotics/franka_ros/blob/develop/franka_description/robots/common/inertial.yaml). The fit constrains mass distributions to the convex collision solids. The link moments are estimates, with no changes to joint armature or policy gains.
- Reuse a single site Jacobian for the arm's velocity and reference updates to offset the drive calculation. The controlled columns still exclude unrelated joints while the site velocity includes base motion.

To reproduce the offline fit, use [FR3 masses](https://github.com/frankarobotics/franka_description/blob/7aeeddc449edf8d62b594f9e36a81da53e7796f9/robots/fr3/inertials.yaml) and the matching FER joint frames. Take the convex hull of unique STL vertices on each link. Use the unique maximizing vertices along the Cartesian product of {−1,0,1} on three axes, their midpoints to the hull vertex mean and the mean. On 128 scrambled SciPy Sobol configurations (seed 0, scaled to FER joint ranges), form joint inertia and gravity per unit point mass using JᵀJ and 9.81 Jz. Fit nonnegative point masses summing to the specified link masses by least squares against the Gaz model. Normalize each target block by its Frobenius norm and add 10⁻⁶ times the squared weight norm. Convert the fitted point sets to central tensors. For link 7, preserve the mass and center and minimize squared tensor change over the same nonnegative support under 0.98 tr(I) ≥ 2 λmax(I) with a rounding margin. Apply the constraint along each violating principal axis until satisfied. This keeps the wrist physically feasible throughout the default independent ±2% inertia variation and requires no new runtime dependencies.

### How it was tested

- Added Lift regression tests for compiled inertia, effort saturation, reversal, reset, mass changes, arm reactivation and command rate using independent zero-speed gravity. Checked the worst-case inertia inequality and repeated the wrist perturbation test. All 100 draws passed. During a disabled hold, the motor command stays fixed and its gravity-free equivalent can drift outside the recommended band as the arm moves (0.0714 N·m or less in these tests).
- Compared bare-arm link torques with [recorded excitation data](https://github.com/marcocognetti/FrankaEmikaPandaDynModel/tree/24d85ce4e648e2e894c832bfeee9b16711eb1a1a/matlab/data/Exciting_Traj/Trajectory_1/rbt_log). With the same identified friction, RMS error fell from 2.31 to 0.33 N·m. In a [separate loaded hold check](https://huggingface.co/datasets/frankzydou/NAD/tree/88838bce278e381a830a71af83e27dfbb1dac414/data/franka/lift_hold/test) it fell from 1.75 to 0.47 N·m.
- Replayed three latched Door recordings with the same actions. Joint 5 now peaks at 12 N·m and the maximum gravity-free rate is 999.999 N·m/s. **The recordings no longer open the door.** Their approach misses the original grasp. Wrist speeds can exceed the nominal FER motion limits. Policies trained against the previous dynamics may need retraining. No real-door experiment was performed.
- Checked multi-arm, mobile, alternate-gripper, tool-free and hand-only setups. Both Sawyer controls without Panda parts retained identical integration-state hashes. The full suite went from 261 to 265 passing tests with 61 skipped and no failures on either version. The existing Black and isort complaints about suction_gripper.py remain.

### How to checkout & try? (for the reviewer)

From a checkout of this branch with robosuite's test dependencies installed, run

```bash
PYTEST_ADDOPTS='-q tests/test_robots/test_panda.py' python -m pytest
python -m pytest
```

## review_answers
1 | Track held motor torque minus current gravity on every disabled step and cap the resume interval at one step. Added a moving-arm pause and reversal regression. | `evidence/transitions.txt`, `evidence/hold.txt`, `tests/test_robots/test_panda.py` and correctness.
2 | Sum current body mass moments through the hinge subtree. Checked startup, a mid-run mass change, the refreshed-constants control and unrelated trajectories. | `evidence/transitions.json`, `evidence/spread.md`, tests and correctness.
3 | Refit only the wrist tensor at fixed mass and center under the worst 2% triangle constraint. Rechecked compiled inertia, hardware residuals, rollouts, timing and video. | `evidence/identify.txt`, `evidence/transitions.txt`, `evidence/hardware.txt`, `evidence/metrics.json`, cost and video.
