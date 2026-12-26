# Fix nut_assembly_square-F01

## case
nut_assembly_square-R01
- P1 | torsional friction 0.3 m on the five boxes of the square nut | kept, fixed
- P2 | torsional friction 0.05 m on the two Panda finger pads | kept, fixed

BASE yes: started from `demo.diff`, whose changes are all in the fix. Extended to every other robosuite model with the same error, plus a test.

## level
Cause: MuJoCo's torsional friction coefficient is a length, the diameter of the contact patch (documentation, case.md S1). robosuite's own model files give 0.05 to 1 m to parts whose contact patch is millimetres to centimetres wide.
- engine | cap the coefficient by geom size | not chosen: the meaning, the default (0.005 m) and the element-wise maximum of the two geoms are documented and intended. MuJoCo does what the model asks. No engine bug, so no engine build was tried.
- simulator core | robosuite caps the coefficient of every geom at sliding friction x geom radius when it builds a model | feasible, not chosen. It would silently override users' own models. It would also be too weak: the cap is 0.030 to 0.044 m on the square nut (`evidence/survey_before.md`). With 0.05 m on nut and pads 1 of the case's 40 results changes, against 8 with 0.005 m (the case's `variants.md`), and at 0.02 m the pads still exceed the friction ceiling 1.30 times (`evidence/key_numbers.md`).
- **model defaults** | correct the wrong numbers where they are written | **chosen**: the cause is the numbers themselves. No code path, no cost.
- special case | change only this scene's nut and the Panda pads (`demo.diff`) | not chosen: it leaves the same error in 8 other objects, the Jaco hand and the ToolHang tool.

Parameter rule: the values are part of the models, so users set nothing. No global default changes: MuJoCo's default, robosuite's generated objects and all other models keep their values. A value is changed only where it is above sliding friction x bounding radius of its geom, which no contact patch of that geom can reach.

## patch
Branch `pjl/nut_assembly_square-F01` in `pjl/fixes/runs/upstream`, commit 37c4feb8217e1424565b5ae5703cb52d374638d5, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. `fix.diff`, `current.diff` and the branch's diff are the same (base.diff is empty).
```diff
diff --git a/docs/modules/objects.md b/docs/modules/objects.md
index 6bd907ac..ae32ec02 100644
--- a/docs/modules/objects.md
+++ b/docs/modules/objects.md
@@ -77,7 +77,7 @@ In the corresponding XML file, a few key definitions must be present. The top-le
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="bread_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.3 0.1"  material="bread" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="bread_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.005 0.1"  material="bread" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.045" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.03" name="top_site"/>
diff --git a/robosuite/environments/manipulation/tool_hang.py b/robosuite/environments/manipulation/tool_hang.py
index 1a603d63..7709a23d 100644
--- a/robosuite/environments/manipulation/tool_hang.py
+++ b/robosuite/environments/manipulation/tool_hang.py
@@ -336,7 +336,7 @@ class ToolHang(ManipulationEnv):
             density=2000.0,
             solref=(0.02, 1.0),
             solimp=(0.998, 0.998, 0.001),
-            friction=(0.95, 0.3, 0.1),
+            friction=(0.95, 0.005, 0.1),
         )
 
         self.tool_args = self.real_tool_args
diff --git a/robosuite/models/assets/grippers/jaco_three_finger_gripper.xml b/robosuite/models/assets/grippers/jaco_three_finger_gripper.xml
index da48f24a..a6613789 100644
--- a/robosuite/models/assets/grippers/jaco_three_finger_gripper.xml
+++ b/robosuite/models/assets/grippers/jaco_three_finger_gripper.xml
@@ -74,14 +74,14 @@
                 <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                 <joint name="joint_thumb" pos="0 0 0" axis="1 0 0" ref="1.1" limited="true" range="0 1.51" damping="0.15"/>
                 <geom name="thumb_proximal_visual" type="mesh" contype="0" conaffinity="0" group="1" euler="0 -1.5707 0" material="grey_plastic_hand" mesh="finger_proximal" />
-                <geom name="thumb_proximal_collision" type="mesh" group="0" mesh="finger_proximal" euler="0 -1.5707 0" friction="1 0.5 0.01" />
+                <geom name="thumb_proximal_collision" type="mesh" group="0" mesh="finger_proximal" euler="0 -1.5707 0" friction="1 0.005 0.01" />
 
                 <body name="thumb_distal" pos="0 -0.003 0.044">
                     <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                     <joint name="joint_thumb_distal" pos="0 0 0" axis="-1 0 0" ref="-0.5" limited="true" range="0 2" damping="0.1" />
                     <geom name="thumb_distal_visual" type="mesh" contype="0" conaffinity="0" group="1" euler="0 -1.5707 0" material="grey_plastic_hand" mesh="finger_distal" />
-                    <geom name="thumb_distal_collision" type="mesh" group="0" mesh="finger_distal" euler="0 -1.5707 0" friction="1 0.5 0.01" />
-                    <geom type="box" group="0" pos="0 -0.003 0.021" quat="0.9914449 0.1305262 0 0" size="0.01 0.005 0.02" name="thumb_tip_collision" solref="0.01 0.25" friction="2 0.05 0.001" />
+                    <geom name="thumb_distal_collision" type="mesh" group="0" mesh="finger_distal" euler="0 -1.5707 0" friction="1 0.005 0.01" />
+                    <geom type="box" group="0" pos="0 -0.003 0.021" quat="0.9914449 0.1305262 0 0" size="0.01 0.005 0.02" name="thumb_tip_collision" solref="0.01 0.25" friction="2 0.005 0.001" />
                     <geom type="box" group="0" pos="0 0.0015 0.023" quat="0.9914449 0.1305262 0 0" size="0.008 0.001 0.018" name="thumb_pad_collision" />
                 </body>
             </body>
@@ -90,14 +90,14 @@
                 <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                 <joint name="joint_index" pos="0 0 0" axis="-1 0 0" ref="1.1" limited="true" range="0 1.51" damping="0.15"/>
                 <geom name="index_proximal_visual" type="mesh" contype="0" conaffinity="0" group="1" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" material="grey_plastic_hand" mesh="finger_proximal" />
-                <geom name="index_proximal_collision" type="mesh" group="0" mesh="finger_proximal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.5 0.01" />
+                <geom name="index_proximal_collision" type="mesh" group="0" mesh="finger_proximal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.005 0.01" />
 
                 <body name="index_distal" pos="0 0.003 0.044">
                     <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                     <joint name="joint_index_distal" pos="0 0 0" axis="1 0 0" ref="-0.5" limited="true" range="0 2" damping="0.1" />
                     <geom name="index_distal_visual" type="mesh" contype="0" conaffinity="0" group="1" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" material="grey_plastic_hand" mesh="finger_distal" />
-                    <geom name="index_distal_collision" type="mesh" group="0" mesh="finger_distal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.5 0.01" />
-                    <geom type="box" group="0" pos="0 0.003 0.021" quat="0.9914449 -0.1305262 0 0" size="0.01 0.005 0.02" name="index_tip_collision" solref="0.01 0.25" friction="2 0.05 0.001" />
+                    <geom name="index_distal_collision" type="mesh" group="0" mesh="finger_distal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.005 0.01" />
+                    <geom type="box" group="0" pos="0 0.003 0.021" quat="0.9914449 -0.1305262 0 0" size="0.01 0.005 0.02" name="index_tip_collision" solref="0.01 0.25" friction="2 0.005 0.001" />
                     <geom type="box" group="0" pos="0 -0.0015 0.023" quat="0.9914449 -0.1305262 0 0" size="0.008 0.001 0.018" name="index_pad_collision" />
                 </body>
             </body>
@@ -106,14 +106,14 @@
                 <joint name="joint_pinky" pos="0 0 0" axis="-1 0 0" ref="1.1" limited="true" range="0 1.51" damping="0.15"/>
                 <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                 <geom name="pinky_proximal_visual" type="mesh" contype="0" conaffinity="0" group="1" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" material="grey_plastic_hand" mesh="finger_proximal" />
-                <geom name="pinky_proximal_collision" type="mesh" group="0" mesh="finger_proximal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.5 0.01" />
+                <geom name="pinky_proximal_collision" type="mesh" group="0" mesh="finger_proximal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.005 0.01" />
 
                 <body name="pinky_distal" pos="0 0.003 0.044">
                     <inertial pos="0.022 0 0" mass="0.01" diaginertia="7.89997e-07 7.89997e-07 8e-08" />
                     <joint name="joint_pinky_distal" pos="0 0 0" axis="1 0 0" ref="-0.5" limited="true" range="0 2" damping="0.1" />
                     <geom name="pinky_distal_visual" type="mesh" contype="0" conaffinity="0" group="1" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" material="grey_plastic_hand" mesh="finger_distal" />
-                    <geom name="pinky_distal_collision" type="mesh" group="0" mesh="finger_distal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.5 0.01" />
-                    <geom type="box" group="0" pos="0 0.003 0.021" quat="0.9914449 -0.1305262 0 0" size="0.01 0.005 0.02" name="pinky_tip_collision" solref="0.01 0.25" friction="2 0.05 0.001" />
+                    <geom name="pinky_distal_collision" type="mesh" group="0" mesh="finger_distal" quat="5.63312174e-04  7.06824957e-01 -5.62863772e-04  7.07388045e-01" friction="1 0.005 0.01" />
+                    <geom type="box" group="0" pos="0 0.003 0.021" quat="0.9914449 -0.1305262 0 0" size="0.01 0.005 0.02" name="pinky_tip_collision" solref="0.01 0.25" friction="2 0.005 0.001" />
                     <geom type="box" group="0" pos="0 -0.0015 0.023" quat="0.9914449 -0.1305262 0 0" size="0.008 0.001 0.018" name="pinky_pad_collision" />
                 </body>
             </body>
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb946348..1409f97f 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -32,7 +32,7 @@
                 <geom type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger1_collision"/>
                 <body name="finger_joint1_tip" pos="0 0.0085 0.056">
                     <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
-                    <geom size="0.008 0.004 0.008" pos="0 -0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad_collision"/>
+                    <geom size="0.008 0.004 0.008" pos="0 -0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.005 0.0001" conaffinity="1" contype="1" name="finger1_pad_collision"/>
                 </body>
             </body>
             <body name="rightfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
@@ -42,7 +42,7 @@
                 <geom quat="0 0 0 1" type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger2_collision"/>
                 <body name="finger_joint2_tip" pos="0 -0.0085 0.056">
                     <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
-                    <geom size="0.008 0.004 0.008" pos="0 0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad_collision"/>
+                    <geom size="0.008 0.004 0.008" pos="0 0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.005 0.0001" conaffinity="1" contype="1" name="finger2_pad_collision"/>
                 </body>
             </body>
         </body>
diff --git a/robosuite/models/assets/objects/bottle.xml b/robosuite/models/assets/objects/bottle.xml
index 5b83fb2f..73326e3a 100644
--- a/robosuite/models/assets/objects/bottle.xml
+++ b/robosuite/models/assets/objects/bottle.xml
@@ -7,8 +7,8 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="bottle_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.3 0.1" material="glass" contype="0" conaffinity="0" group="1"/>
-        <geom pos="0 0 0" mesh="bottle_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.3 0.1" material="glass" group="0"/>
+        <geom pos="0 0 0" mesh="bottle_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.005 0.1" material="glass" contype="0" conaffinity="0" group="1"/>
+        <geom pos="0 0 0" mesh="bottle_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.005 0.1" material="glass" group="0"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.082" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.075" name="top_site"/>
diff --git a/robosuite/models/assets/objects/bread.xml b/robosuite/models/assets/objects/bread.xml
index a5796c20..38071c80 100644
--- a/robosuite/models/assets/objects/bread.xml
+++ b/robosuite/models/assets/objects/bread.xml
@@ -7,7 +7,7 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="bread_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.3 0.1"  material="bread" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="bread_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.005 0.1"  material="bread" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.045" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.03" name="top_site"/>
diff --git a/robosuite/models/assets/objects/can.xml b/robosuite/models/assets/objects/can.xml
index d9c222b3..9416fe4d 100644
--- a/robosuite/models/assets/objects/can.xml
+++ b/robosuite/models/assets/objects/can.xml
@@ -7,7 +7,7 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="can_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="100" friction="0.95 0.3 0.1" material="coke" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="can_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="100" friction="0.95 0.005 0.1" material="coke" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.06" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.04" name="top_site"/>
diff --git a/robosuite/models/assets/objects/cereal.xml b/robosuite/models/assets/objects/cereal.xml
index 708de0f5..b4d0fa70 100644
--- a/robosuite/models/assets/objects/cereal.xml
+++ b/robosuite/models/assets/objects/cereal.xml
@@ -7,7 +7,7 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="cereal_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="150" friction="0.95 0.3 0.1" material="cereal" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="cereal_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="150" friction="0.95 0.005 0.1" material="cereal" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.10" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.03" name="top_site"/>
diff --git a/robosuite/models/assets/objects/door.xml b/robosuite/models/assets/objects/door.xml
index 5ef1c5a6..90c38514 100644
--- a/robosuite/models/assets/objects/door.xml
+++ b/robosuite/models/assets/objects/door.xml
@@ -21,7 +21,7 @@
               <body name="door" pos="0.3 0 0">
                   <inertial pos="0.0296816 -0.00152345 0" quat="0.701072 0 0 0.713091" mass="2.43455" diaginertia="0.0913751 0.0521615 0.043714" />
                   <joint name="hinge" pos="0.255 0 0" axis="0 0 1" range="0.0 0.4" damping="1" frictionloss="1" limited="true"/>
-                  <geom size="0.22 0.02 .29" type="box" friction="1 1 1" group="1" name="panel" material="MatDarkWood"/>
+                  <geom size="0.22 0.02 .29" type="box" friction="1 0.005 1" group="1" name="panel" material="MatDarkWood"/>
                   <body name="latch" pos="-0.175 0 -0.025">
                       <inertial pos="-0.017762 0.0138544 0" quat="0.365653 0.605347 -0.36522 0.605365" mass="0.1" diaginertia="0.0483771 0.0410001 0.0111013" />
                       <geom fromto="0 0 0 0 -0.125 0" size="0.025" type="cylinder" group="1" name="handle_base" material="MatMetal"/>
diff --git a/robosuite/models/assets/objects/door_lock.xml b/robosuite/models/assets/objects/door_lock.xml
index 5337073f..00c26d76 100644
--- a/robosuite/models/assets/objects/door_lock.xml
+++ b/robosuite/models/assets/objects/door_lock.xml
@@ -21,7 +21,7 @@
               <body name="door" pos="0.3 0 0">
                   <inertial pos="0.0296816 -0.00152345 0" quat="0.701072 0 0 0.713091" mass="2.43455" diaginertia="0.0913751 0.0521615 0.043714" />
                   <joint name="hinge" pos="0.255 0 0" axis="0 0 1" range="0.0 0.4" damping="1" frictionloss="1" limited="true"/>
-                  <geom size="0.22 0.02 .29" type="box" friction="1 1 1" group="0" name="panel" material="MatDarkWood"/>
+                  <geom size="0.22 0.02 .29" type="box" friction="1 0.005 1" group="0" name="panel" material="MatDarkWood"/>
                   <body name="latch" pos="-0.175 0 -0.025">
                       <inertial pos="-0.017762 0.0138544 0" quat="0.365653 0.605347 -0.36522 0.605365" mass="0.1" diaginertia="0.0483771 0.0410001 0.0111013" />
                       <joint name="latch_joint" pos="0 0 0" axis="0 1 0" range="-1.57 1.57" frictionloss="0.1" damping="0" limited="true" springref="0" stiffness="1" />
diff --git a/robosuite/models/assets/objects/lemon.xml b/robosuite/models/assets/objects/lemon.xml
index 6b2c6a2f..148400ac 100644
--- a/robosuite/models/assets/objects/lemon.xml
+++ b/robosuite/models/assets/objects/lemon.xml
@@ -7,7 +7,7 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="lemon_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.3 0.1"  material="lemon" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="lemon_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="50" friction="0.95 0.005 0.1"  material="lemon" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.035" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.02" name="top_site"/>
diff --git a/robosuite/models/assets/objects/milk.xml b/robosuite/models/assets/objects/milk.xml
index c6a2404f..3edde20c 100644
--- a/robosuite/models/assets/objects/milk.xml
+++ b/robosuite/models/assets/objects/milk.xml
@@ -7,7 +7,7 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" mesh="milk_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="100" friction="0.95 0.3 0.1" material="ceramic" group="0" condim="4"/>
+        <geom pos="0 0 0" mesh="milk_mesh" type="mesh" solimp="0.998 0.998 0.001" solref="0.001 1" density="100" friction="0.95 0.005 0.1" material="ceramic" group="0" condim="4"/>
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.085" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.075" name="top_site"/>
diff --git a/robosuite/models/assets/objects/round-nut.xml b/robosuite/models/assets/objects/round-nut.xml
index 894547e5..a4e274f7 100644
--- a/robosuite/models/assets/objects/round-nut.xml
+++ b/robosuite/models/assets/objects/round-nut.xml
@@ -6,15 +6,15 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="-0.04245 0 0.0" size="0.01125 0.0225 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0.04245 0 0.0" size="0.01125 0.0225 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0 -0.04245 0.0" size="0.0225 0.01125 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0 0.04245 0.0" size="0.0225 0.01125 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="-0.03 -0.03 0.0" size="0.01125 0.0225 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0.03 0.03 0.0" size="0.01125 0.0225 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0.03 -0.03 0.0" size="0.0225 0.01125 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="-0.03 0.03 0.0" size="0.0225 0.01125 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
-        <geom pos="0.06 0 0.0" size="0.02525 0.015875 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="-0.04245 0 0.0" size="0.01125 0.0225 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0.04245 0 0.0" size="0.01125 0.0225 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0 -0.04245 0.0" size="0.0225 0.01125 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0 0.04245 0.0" size="0.0225 0.01125 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="-0.03 -0.03 0.0" size="0.01125 0.0225 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0.03 0.03 0.0" size="0.01125 0.0225 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0.03 -0.03 0.0" size="0.0225 0.01125 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="-0.03 0.03 0.0" size="0.0225 0.01125 0.01" axisangle='0 0 1 0.785398' type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
+        <geom pos="0.06 0 0.0" size="0.02525 0.015875 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="smetal" />
         <site rgba="1 0 0 1" size="0.005" pos="0.06 0 0.0" name="handle_site"/>
         <site rgba="1 0 0 1" size="0.003" pos="0 0 0" name="center_site"/>
       </body>
diff --git a/robosuite/models/assets/objects/square-nut.xml b/robosuite/models/assets/objects/square-nut.xml
index b33db2e8..93a77a03 100644
--- a/robosuite/models/assets/objects/square-nut.xml
+++ b/robosuite/models/assets/objects/square-nut.xml
@@ -6,11 +6,11 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="-0.03325 0 0" size="0.0105 0.04375 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.2" group="0" condim="4" material="bmetal" />
-        <geom pos="0.0 0.03325 0" size="0.03125 0.0105 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="bmetal" />
-        <geom pos="0.0 -0.03325 0" size="0.03125 0.0105 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="bmetal" />
-        <geom pos="0.03325 0 0" size="0.0105 0.04375 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="bmetal" />
-        <geom pos="0.054 0 0" size="0.02525 0.015875 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.3 0.1" group="0" condim="4" material="bmetal" />
+        <geom pos="-0.03325 0 0" size="0.0105 0.04375 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.2" group="0" condim="4" material="bmetal" />
+        <geom pos="0.0 0.03325 0" size="0.03125 0.0105 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="bmetal" />
+        <geom pos="0.0 -0.03325 0" size="0.03125 0.0105 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="bmetal" />
+        <geom pos="0.03325 0 0" size="0.0105 0.04375 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="bmetal" />
+        <geom pos="0.054 0 0" size="0.02525 0.015875 0.01" type="box" solimp="0.998 0.998 0.001" solref="0.02 1" density="100" friction="0.95 0.005 0.1" group="0" condim="4" material="bmetal" />
         <site rgba="1 0 0 1" size="0.005" pos="0.054 0 0" name="handle_site"/>
         <site rgba="1 0 0 1" size="0.003" pos="0 0 0" name="center_site"/>
       </body>
diff --git a/tests/test_models/test_torsional_friction.py b/tests/test_models/test_torsional_friction.py
new file mode 100644
index 00000000..3fd10f46
--- /dev/null
+++ b/tests/test_models/test_torsional_friction.py
@@ -0,0 +1,54 @@
+"""
+Checks that no object or gripper resists twisting more strongly than its own size allows.
+
+MuJoCo's torsional friction coefficient is a length, the size of the contact patch. The torque that sliding friction can
+give about a contact normal is at most (sliding coefficient) x (normal force) x (radius of the patch), and the radius of
+the patch is at most the bounding radius of the geom. MuJoCo's own default (0.005 m) is always accepted.
+"""
+
+import inspect
+
+import pytest
+
+import robosuite as suite
+from robosuite.models.grippers import ALL_GRIPPERS, gripper_factory
+from robosuite.models.objects import MujocoXMLObject, xml_objects
+from robosuite.models.world import MujocoWorldBase
+
+MUJOCO_DEFAULT = 0.005  # torsional friction (m)
+
+XML_OBJECTS = [
+    cls
+    for _, cls in inspect.getmembers(xml_objects, inspect.isclass)
+    if issubclass(cls, MujocoXMLObject) and cls.__module__ == xml_objects.__name__
+]
+
+
+def check_torsional_friction(model):
+    for i in range(model.ngeom):
+        if model.geom_contype[i] == 0 and model.geom_conaffinity[i] == 0:
+            continue  # visual geom
+        sliding, torsional, _ = model.geom_friction[i]
+        limit = max(MUJOCO_DEFAULT, sliding * model.geom_rbound[i])
+        assert torsional <= limit, f"{model.geom(i).name}: torsional friction {torsional} m is above {limit:.3f} m"
+
+
+@pytest.mark.parametrize("cls", XML_OBJECTS)
+def test_xml_objects(cls):
+    world, obj = MujocoWorldBase(), cls(name="object")
+    world.merge_assets(obj)
+    world.worldbody.append(obj.get_obj())
+    check_torsional_friction(world.get_model(mode="mujoco"))
+
+
+@pytest.mark.parametrize("name", sorted(name for name in ALL_GRIPPERS if name is not None))
+def test_grippers(name):
+    world = MujocoWorldBase()
+    world.merge(gripper_factory(name))
+    check_torsional_friction(world.get_model(mode="mujoco"))
+
+
+def test_tool_hang():
+    env = suite.make("ToolHang", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
+    check_torsional_friction(env.sim.model._model)
+    env.close()
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`$UPSTREAM`: `"moved": false`; `git fetch origin master` gave the same commit). Both parts are still there.
No issue or PR on this subject found. Searched on GitHub, in robosuite and in MuJoCo: "torsional friction", "friction nut", "gripper friction", "condim". Related open robosuite PRs:
- https://github.com/ARISE-Initiative/robosuite/pull/876 : slow turning of held objects, a solver effect. Different files. See `## correctness`.
- https://github.com/ARISE-Initiative/robosuite/pull/878 : also edits `panda_gripper.xml` (inertias). A merge of the two was not tried.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/nut_assembly_square-F01 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py sim/env-5ce6643f3092/bin/python --jobs 6`: exit 0.
- before: 260 passed, 61 skipped, 1 failed. After: 291 passed, 61 skipped, 1 failed (the same test).
- changed: only the 31 new tests, absent -> passed.

New test `tests/test_models/test_torsional_friction.py`: no geom of an XML object, a gripper or ToolHang may have a torsional coefficient above sliding friction x its bounding radius (MuJoCo's default is always accepted). On the unfixed models: 13 failed, 18 passed in 1.45s; the failures are the 9 objects, the Panda gripper, the two Jaco grippers and ToolHang (`runs/newtest_as_is.txt`).
Style: black 22.10.0 and isort 5.13.2 (the versions of `.pre-commit-config.yaml`) pass on the two Python files.

## generality
**Where it occurs.** `evidence/survey.py` compiles 67 models (XML objects, grippers, environments, robots) and lists every geom that can touch something and has a coefficient above 0.01 m (`survey_before.md`, `survey_after.md`).

| model | as is (m) | sliding friction x bounding radius (m) | fixed (m) |
|---|---|---|---|
| square nut, round nut | 0.3 | 0.026 to 0.044 | 0.005 |
| milk, bread, cereal, can, lemon, bottle | 0.3 | 0.038 to 0.098 | 0.005 |
| door panel (with and without lock) | 1 | 0.365 | 0.005 |
| ToolHang tool | 0.3 | 0.007 to 0.079 | 0.005 |
| Panda finger pads | 0.05 | 0.024 | 0.005 |
| Jaco finger links; fingertips | 0.5; 0.05 | 0.034; 0.046 | 0.005 |

After the fix nothing is above the limit. Left alone:
- Spot's feet: 0.02 m, limit 0.029 m.
- `CylinderObject`: default 0.01 m, plausible.
- Omron base: 0.3 m only on visual geoms, which touch nothing.

**Bench without a robot** (`evidence/bench.py`, `bench.md`): two pads squeeze a block with 15 N each. Torque at 5 deg, as a ratio to the friction ceiling:

| pad | contacts with condim 4, as is | fixed |
|---|---|---|
| Panda | 6.10 to 7.55 | 0.47 to 0.58 |
| Jaco fingertip | 4.07 to 5.36 | 0.61 to 0.79 |

**Where it acts.** Only in contacts with `condim` 4 or more (`evidence/condim.md`). Objects made by robosuite's generators, such as the Lift cube, mostly have condim 3.

**Other environments** (`evidence/envs.sh`, `envs.md`; 22 environment/robot pairs, 2 seeds each):
- bit-identical: Lift (Panda, Sawyer, IIWA, Jaco), Stack, Door, Wipe, ToolHang, TwoArmLift, TwoArmHandover, TwoArmPegInHole, TwoArmTransport;
- changed: NutAssemblySquare, NutAssemblyRound, and the four PickPlace environments, all with the wrong objects.

Limits of this check:
- Door, Wipe and the two-arm runs used random actions, not a grasp.
- My simple grasp did not lift anything with the Jaco hand, nor bread with Sawyer, nor milk with UR5e, with or without the fix. For Jaco the evidence is the bench.
- In ToolHang the wrong value acts at the tool's rings, which touch nothing until the tool is hung (`toolhang.py`). Hanging was not run.

## cost
`bash evidence/cost.sh OUTDIR FIX.diff EXPORTS` (calls `pjl/cost.py` with the scene and five environments); `runs/cost/`, copy in `evidence/cost.md`. Nothing is `open`.

pass: run time +0.1 % (98 % interval -0.5 to +1.0 %, limit 5 %) over 6 environments, 36 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 1.55 | 1.55 | +0.0 % | 776 | 776 |
| NutAssemblyRound | 3 | 0.42 | 0.42 | +1.1 % | 778 | 780 |
| PickPlaceCan | 3 | 0.40 | 0.39 | -1.6 % | 773 | 776 |
| PickPlaceMilk | 3 | 0.38 | 0.38 | +0.5 % | 790 | 775 |
| Lift | 3 | 0.34 | 0.34 | -0.8 % | 793 | 792 |
| Door | 3 | 0.40 | 0.40 | +0.4 % | 783 | 779 |

The wrong value acts in the scene, NutAssemblyRound, PickPlaceCan and PickPlaceMilk. It does not act in the Lift and Door runs, which are bit-identical. The fix adds no code, so there is no cost to reduce; memory differs by at most 15 MB, in both directions.
For the five environments the time is the control loop's alone. A first measurement (`runs/cost_unequal_steps/`) also passed but is not used: its test torque ran for more steps as is than with the fix, which made the fix look up to 50 % faster.

## correctness
**Key measurement** (`evidence/key_numbers.md`; the case's `twist.py` and `page_numbers.py` on `$RUN` logs with `--diff fix.diff`). Largest pad torque / friction ceiling while carrying:

| seed | as is | fixed | time above 1, as is -> fixed |
|---|---|---|---|
| 4 | 3.00 | 0.99 | 0.822 s -> 0 s |
| 7 | 5.69 | 0.68 | 0.902 s -> 0 s |

Seed 4 now turns 67.5 deg in the grip instead of 1.2 deg.

**Results.** On the case's 40 episodes (seeds 0-19, both placements) every scene metric equals the demo correction's, so its flip result holds: 8 of 40 change, a harmless change flips 0 of 80. State hashes differ from the demo's in all 40. In seed 4, the one compared in full, only the unused round nut differs, by at most 3e-11.

**Why 0.005 m.** It is MuJoCo's default. The 1 to 4 contact points of a pad already give the resistance of its area through sliding friction, so the coefficient only has to cover the patch at each point. Of the values run on seed 4, it is the one that stays below the ceiling: 0.01 m gives 1.06 and 0.02 m gives 1.30. The exact value matters little: 0, 0.002 and 0.005 m give the same 40 results (the case's `variants.md`).

**Can objects still be picked up?** `evidence/stats.sh`, `stats.md`: Panda, 6 objects, 16 random grasps each, coefficient set on objects and pads.

| coefficient (m) | held |
|---|---|
| 0.3 | 94 of 96 |
| 0.005 | 96 of 96 |

The 0.3 row sets the pads to 0.3 m too; objects dominate that contact as is, so the acting value is the same. The cereal box was pushed by the bin and gripped up to 53 mm from the intended place, a harder test than planned.

**Side effect: held objects turn a little more.**
- Median turn over the 2.5 s of lift and hold: 0.04 to 1.40 deg with 0.005 m, against 0.00 to 0.10 deg. Largest: round nut 12 deg, cereal 18 deg, bread 29 deg.
- For the round nut and the cereal box most of it is the solver's slow creep, which the oversized coefficient hid. With `impratio` 200 instead of 20 the largest turn falls from 12.4 to 2.7 deg and from 17.9 to 3.1 deg (`evidence/creep.md`). This creep is not physical. It is the subject of the open PR 876 and is not changed here.
- For the bread it does not fall (28.5 and 30.0 deg). The turn is over before the last 0.5 s of the hold (median 0.03 deg there). Its cause was not isolated.

**Not changed.** Sliding friction, rolling friction, condim, masses and solver settings. The rolling coefficients (0.1 to 1 m) are also too long, but they act only with condim 6, which only Spot's feet have.
No MuJoCo warnings in any run of `envs.md`; largest speeds are equal except where trajectories differ.

## interactions
No fix was approved before this one (`pjl/history.md (not included)` is empty), so no code is shared.
`$RUN --seed 4 --base pjl/fixes/nut_assembly_square-F01/current.diff` gives the same state hash (2e49e5cad4f0f62a...) as `--base <casedir>/base.diff --diff fix.diff`, so the key measurement above holds for the new current version.

## video
`evidence/key.mp4` (0.46 MB, 8.8 s), made with the real fix; same camera, seed and window as the case's:
```bash
F=pjl/fixes/nut_assembly_square-F01; C=pjl/cases/nut_assembly_square-R01
$RUN --seed 4 --out $F/runs/fixed --base $C/base.diff --diff $F/fix.diff
$VIDEO $C/runs/as_is $F/runs/fixed --out $F/evidence/key.mp4 --cam peg --t0 5.8 --t1 8.0 --slow 4 --labels "as is" "fixed"
```
At 7.1 s: left, the nut lies level on the peg in the grip; right, it has turned and hangs beside the peg.

Helper scripts (outputs and exports are arguments): `bash evidence/envs.sh OUTDIR EXPORT_AS_IS EXPORT_FIXED JOBS`, `bash evidence/stats.sh OUTDIR EXPORT_AS_IS JOBS`, `bash evidence/cost.sh OUTDIR FIX.diff EXPORTS`, `bash evidence/on.sh EXPORT SCRIPT ARGS`.

## balance
Knobs, flags, gates, extra code paths: none. The fix is numbers in model files, one number in `tool_hang.py`, the same number in the documentation's example, and one test.
- One value for all parts is simpler than a value per geom from its size. The cost is precision: the true patch of each contact is unknown. The case's test shows the results do not depend on it from 0 to 0.005 m.
- The other objects, the Jaco hand and the door are beyond the scene, but they carry the same impossible number; leaving them would keep the bug for their users.
- The test is there because the number was copied from file to file since 2018.

## pr_text
Fix torsional friction of objects and grippers that exceeds their size

MuJoCo's torsional friction coefficient (the second `friction` number) is a length: it ["can be interpreted as the diameter of the surface contact patch"](https://mujoco.readthedocs.io/en/stable/computation/index.html), and its default is 0.005 m. Several robosuite models use much larger values:

| model | before | after |
|---|---|---|
| square and round nut, milk, bread, cereal, can, lemon, bottle | 0.3 | 0.005 |
| tool in `ToolHang` | 0.3 | 0.005 |
| door panel | 1 | 0.005 |
| Panda finger pads (16 x 16 mm) | 0.05 | 0.005 |
| Jaco finger links / fingertips | 0.5 / 0.05 | 0.005 |

0.3 m describes a contact patch 300 mm wide. MuJoCo takes the larger value of the two geoms, so an object held between two small pads could hardly turn.

**Effect.** In `NutAssemblySquare` with the Panda, the pads resisted twisting with up to 3.0 times the torque that friction can give on their area (sliding friction x normal force x distance to the pad's corner). With this change the ratio stays at or below 0.99 in the same episode. A nut that lands crooked on the peg now turns in the grip instead of staying rigid.

**What changes for users**
- Behaviour changes in the nut assembly and pick-and-place environments. In 40 scripted `NutAssemblySquare` episodes, 8 outcomes changed (7 success to failure, 1 failure to success). Policies and recorded demonstrations for these tasks may behave differently.
- Random Panda grasps of six objects still hold: 96 of 96, against 94 of 96 with 0.3 m.
- Held objects can turn slowly in the grip, which the large value used to hide. This is the solver effect addressed in #876.
- `Lift`, `Stack`, `Door`, `Wipe`, `ToolHang` and the four two-arm environments gave bit-identical trajectories in short test runs.
- No measurable change in run time.

**Changes**
- Set the torsional coefficient to MuJoCo's default in the models above. Sliding and rolling friction are unchanged.
- Update the example in `docs/modules/objects.md`.
- Add `tests/test_models/test_torsional_friction.py`: no object or gripper geom may have a torsional coefficient above its sliding friction times its bounding radius.
