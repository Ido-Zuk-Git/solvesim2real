# Fix open_cabinet-F02

## case
open_cabinet-R02. Kept parts, all covered by this fix:
- P1: the finger collides as a solid wedge; the hollow behind the fingertip is filled.
- P2: the pad is a flat 16 x 16 mm box at 33-49 mm; the real tip is 18 x 18 mm at 36-54 mm with two crossed grooves.
- P3: the fingers are mounted 52.4 mm from the flange instead of 58.4 mm.

Base decision: BASE yes. The demo was the starting point: same mount, tip, grooves and contact settings. Changed: the metal finger is now the three boxes of Franka's own description instead of four meshes; the tip is one small mesh used four times instead of five different ones; the grip site is at 103.4 mm (Franka's TCP, the centre of the tip) instead of 103.0 mm; the gripper class lists the new geoms; a thin metal plate closes the end of each finger (see `## correctness`, "Fingers on a table"); and models saved before the change still load.
One `minor:` correction of `ruling.md` was made in `explanation.html`, in two places (table under Figure 1, row N; table of Section "open"): "3218 N at 9.9 s" is now "at most 3836 N, at 9.82 s". `case.md` still has the old number.

## level
Cause: the contact shapes and positions in robosuite's own model file of the gripper, `panda_gripper.xml`. Every robot with a `PandaGripper` loads it.
- engine | collide the concave mesh as it is | MuJoCo replaces a mesh by its convex hull by design and tells the user to decompose it [case S4] | not an engine bug; not chosen
- simulator core | decompose concave collision meshes automatically when a model is loaded | would not help: the contact mesh `finger.stl` is itself a wedge, without the bend (rays on the file, `ruling.md`); it would also add a dependency and change every other model | not chosen
- model defaults | correct shapes, mount and grip site in `panda_gripper.xml` | feasible, and the cause is here | **chosen**
- special case | other fingers only for some tasks or cabinets | the real hand has one shape | not chosen

One change is in the core, in `Task.generate_id_mappings`. It looks up every geom of the gripper class in the loaded model and stopped with an error when a model saved by an earlier version lacked the new ones. That would have made recorded Panda demonstrations unloadable. It now skips geoms that the loaded model does not have.

Parameter rule: shape, mount and grip site are dimensions of this one hand, not global options. They apply automatically wherever a `PandaGripper` is used, and nowhere else (`## generality`).

## patch
Branch `pjl/open_cabinet-F02` in `pjl/fixes/runs/upstream`, commit f67dd22dc86122c6247b70214dbc0fea945f2f33, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. The earlier fix open_cabinet-F01 is in robocasa and shares no file with it. No git identity on this machine: the author is a placeholder and must be set before anything is pushed.
```diff
diff --git a/robosuite/models/assets/grippers/panda_gripper.xml b/robosuite/models/assets/grippers/panda_gripper.xml
index fb946348..e5e15db4 100644
--- a/robosuite/models/assets/grippers/panda_gripper.xml
+++ b/robosuite/models/assets/grippers/panda_gripper.xml
@@ -2,7 +2,8 @@
     <asset>
         <mesh name="hand" file="meshes/panda_gripper/hand.stl" />
         <mesh name="hand_vis" file="meshes/panda_gripper/hand_vis.stl" />
-        <mesh name="finger" file="meshes/panda_gripper/finger.stl" />
+        <!-- a quarter of the 18 x 18 mm fingertip: the real one has two crossed V grooves, 1.95 mm deep and 110 degrees wide -->
+        <mesh name="fingertip_quarter" vertex="0.002785 0 0.002785  0.002785 0 0.009  0.009 0 0.002785  0.009 0 0.009  0 0.00195 0  0 0.00195 0.009  0.009 0.00195 0  0.009 0.00195 0.009  0 0.015 0  0 0.015 0.009  0.009 0.015 0  0.009 0.015 0.009" />
         <mesh name="finger_vis" file="meshes/panda_gripper/finger_vis.stl" />
         <mesh name="finger_vis2" file="meshes/panda_gripper/finger_longer.stl" />
     </asset>
@@ -17,7 +18,7 @@
             <geom pos="0 0 0." quat="0.707107 0 0 0.707107" type="mesh" contype="0" conaffinity="0" group="1" mesh="hand_vis" name="hand_visual" rgba="1 1 1 1" />
             <geom pos="0 0 0." quat="0.707107 0 0 0.707107" type="mesh" mesh="hand"  group="0" name="hand_collision"/>
             <!-- This site was added for visualization. -->
-            <body name="eef" pos="0 0 0.097" quat="1 0 0 0">
+            <body name="eef" pos="0 0 0.1034" quat="1 0 0 0">
                 <site name="grip_site" pos="0 0 0" size="0.01 0.01 0.01" rgba="1 0 0 0.5" type="sphere" group="1"/>
                 <site name="ee_x" pos="0.1 0 0" size="0.005 .1"  quat="0.707105  0 0.707108 0 " rgba="1 0 0 0" type="cylinder" group="1"/>
                 <site name="ee_y" pos="0 0.1 0" size="0.005 .1" quat="0.707105 0.707108 0 0" rgba="0 1 0 0" type="cylinder" group="1"/>
@@ -25,24 +26,39 @@
                 <!-- This site was added for visualization. -->
                 <site name="grip_site_cylinder" pos="0 0 0" size="0.005 10" rgba="0 1 0 0.3" type="cylinder" group="1"/>
             </body>
-            <body name="leftfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
+            <!-- Mount, grip site and boxes of the metal finger: Franka's description (franka_ros, franka_hand.xacro).
+                 Fingertips: Product Manual Franka Hand, Figures 5.6 and 5.7. The end plates stand
+                 out 0.5 mm, so that a table touches metal: on the tips' friction the fingers would stick there, not close. -->
+            <body name="leftfinger" pos="0 0 0.0584" quat="0.707107 0 0 0.707107">
                 <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
                 <joint name="finger_joint1" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="0.0 0.04" damping="100" armature="1.0" frictionloss="1.0"/>
                 <geom type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger1_visual" rgba="0.499 0.499 0.499 1" />
-                <geom type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger1_collision"/>
+                <geom size="0.011 0.0075 0.01" pos="0 0.0185 0.011" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger1_collision"/>
+                <geom size="0.011 0.0044 0.0019" pos="0 0.0068 0.0022" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger1_slide_collision"/>
+                <geom size="0.00875 0.0035 0.01175" pos="0 0.0159 0.02835" quat="0.965926 0.258819 0 0" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger1_bend_collision"/>
+                <geom size="0.009 0.006 0.0005" pos="0 0.009 0.054" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger1_end_collision"/>
                 <body name="finger_joint1_tip" pos="0 0.0085 0.056">
                     <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
-                    <geom size="0.008 0.004 0.008" pos="0 -0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad_collision"/>
+                    <geom pos="0 -0.0085 -0.011" quat="1 0 0 0" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad_collision"/>
+                    <geom pos="0 -0.0085 -0.011" quat="1 0 1 0" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad2_collision"/>
+                    <geom pos="0 -0.0085 -0.011" quat="0 0 1 0" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad3_collision"/>
+                    <geom pos="0 -0.0085 -0.011" quat="1 0 -1 0" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger1_pad4_collision"/>
                 </body>
             </body>
-            <body name="rightfinger" pos="0 0 0.0524" quat="0.707107 0 0 0.707107">
+            <body name="rightfinger" pos="0 0 0.0584" quat="0.707107 0 0 0.707107">
                 <inertial pos="0 0 0.05" mass="0.1" diaginertia="0.01 0.01 0.005" />
                 <joint name="finger_joint2" pos="0 0 0" axis="0 1 0" type="slide" limited="true" range="-0.04 0.0" damping="100" armature="1.0" frictionloss="1.0"/>
                 <geom quat="0 0 0 1" type="mesh" contype="0" conaffinity="0" group="1" mesh="finger_vis" name="finger2_visual" rgba="0.499 0.499 0.499 1" />
-                <geom quat="0 0 0 1" type="mesh" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" mesh="finger" name="finger2_collision"/>
+                <geom size="0.011 0.0075 0.01" pos="0 -0.0185 0.011" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger2_collision"/>
+                <geom size="0.011 0.0044 0.0019" pos="0 -0.0068 0.0022" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger2_slide_collision"/>
+                <geom size="0.00875 0.0035 0.01175" pos="0 -0.0159 0.02835" quat="0.965926 -0.258819 0 0" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger2_bend_collision"/>
+                <geom size="0.009 0.006 0.0005" pos="0 -0.009 0.054" type="box" group="0" conaffinity="1" contype="0" solref="0.02 1" friction="1 0.005 0.0001" condim="4" name="finger2_end_collision"/>
                 <body name="finger_joint2_tip" pos="0 -0.0085 0.056">
                     <inertial pos="0 0 0" quat="0 0 0 1" mass="0.01" diaginertia="0.01 0.01 0.01" />
-                    <geom size="0.008 0.004 0.008" pos="0 0.005 -0.015" quat="0 0 0 1" type="box" group="0" solref="0.01 0.5" friction = "2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad_collision"/>
+                    <geom pos="0 0.0085 -0.011" quat="0 0 0 1" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad_collision"/>
+                    <geom pos="0 0.0085 -0.011" quat="0 -1 0 1" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad2_collision"/>
+                    <geom pos="0 0.0085 -0.011" quat="0 1 0 0" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad3_collision"/>
+                    <geom pos="0 0.0085 -0.011" quat="0 1 0 1" type="mesh" mesh="fingertip_quarter" group="0" solref="0.01 0.5" friction="2 0.05 0.0001" conaffinity="1" contype="1" name="finger2_pad4_collision"/>
                 </body>
             </body>
         </body>
diff --git a/robosuite/models/grippers/panda_gripper.py b/robosuite/models/grippers/panda_gripper.py
index 738d49f9..000c53c9 100644
--- a/robosuite/models/grippers/panda_gripper.py
+++ b/robosuite/models/grippers/panda_gripper.py
@@ -27,12 +27,12 @@ class PandaGripperBase(GripperModel):
 
     @property
     def _important_geoms(self):
-        return {
-            "left_finger": ["finger1_collision", "finger1_pad_collision"],
-            "right_finger": ["finger2_collision", "finger2_pad_collision"],
-            "left_fingerpad": ["finger1_pad_collision"],
-            "right_fingerpad": ["finger2_pad_collision"],
-        }
+        geoms = {}
+        for side, finger in (("left", "finger1"), ("right", "finger2")):
+            pads = [f"{finger}_{part}_collision" for part in ("pad", "pad2", "pad3", "pad4")]
+            geoms[f"{side}_finger"] = [f"{finger}{part}_collision" for part in ("", "_slide", "_bend", "_end")] + pads
+            geoms[f"{side}_fingerpad"] = pads
+        return geoms
 
 
 class PandaGripper(PandaGripperBase):
diff --git a/robosuite/models/tasks/task.py b/robosuite/models/tasks/task.py
index 61ca748f..0f345be4 100644
--- a/robosuite/models/tasks/task.py
+++ b/robosuite/models/tasks/task.py
@@ -149,6 +149,9 @@ class Task(MujocoWorldBase):
         ]
         models.extend(top_level_bodies)
 
+        # A saved model (e.g. of a recorded demonstration) can lack geoms that were added to a robot or object since
+        sim_geoms = set(sim.model.geom_names)
+
         # Parse all mujoco models from robots and objects
         for model in models:
             if isinstance(model, str):
@@ -162,8 +165,9 @@ class Task(MujocoWorldBase):
                 # Grab model class name and visual IDs
                 cls = str(type(model)).split("'")[1].split(".")[-1]
                 inst = model.name
+                geoms = [geom for geom in model.visual_geoms + model.contact_geoms if geom in sim_geoms]
                 id_groups = [
-                    get_ids(sim=sim, elements=model.visual_geoms + model.contact_geoms, element_type="geom"),
+                    get_ids(sim=sim, elements=geoms, element_type="geom"),
                     get_ids(sim=sim, elements=model.sites, element_type="site"),
                 ]
             group_types = ("geom", "site")
diff --git a/tests/test_grippers/test_panda_gripper.py b/tests/test_grippers/test_panda_gripper.py
index 7b785a71..0434877e 100644
--- a/tests/test_grippers/test_panda_gripper.py
+++ b/tests/test_grippers/test_panda_gripper.py
@@ -1,8 +1,14 @@
 """
 Tests panda gripper on grabbing task
 """
+import xml.etree.ElementTree as ET
 
+import mujoco
+import numpy as np
+
+import robosuite
 from robosuite.models.grippers import GripperTester, PandaGripper
+from robosuite.utils.mjcf_utils import new_joint
 
 
 def test_panda_gripper():
@@ -24,6 +30,87 @@ def panda_gripper_tester(render, total_iters=1, test_y=True):
     tester.close()
 
 
+def test_panda_gripper_closes_behind_bar():
+    """
+    The real fingers are bent: they pinch a bar held between the fingertips, and close behind one that sits deeper
+    """
+    gripper = PandaGripper()
+    tip = 0.0584 + 0.054  # end of the fingers, from the flange
+
+    def opening(depth, radius=0.006):
+        root = ET.fromstring(gripper.get_xml())
+        hand = root.find("./worldbody/body")
+        # a slide joint, as on an arm the hand is not part of the world: it does not collide with its own fingers
+        hand.insert(0, new_joint(name="hand", type="slide", axis="0 0 1", damping="1000"))
+        bar = {"type": "cylinder", "size": f"{radius} 0.1", "pos": f"0 0 {tip - depth}", "quat": "1 0 1 0"}
+        ET.SubElement(root.find("worldbody"), "geom", bar)
+        ET.SubElement(root, "option", gravity="0 0 0", cone="elliptic", impratio="20")
+        model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
+        data = mujoco.MjData(model)
+        fingers = [model.joint(name).qposadr[0] for name in gripper.joints]
+        data.qpos[fingers] = [0.04, -0.04]
+        data.ctrl[:] = 0
+        mujoco.mj_step(model, data, 1000)
+        return data.qpos[fingers[0]] - data.qpos[fingers[1]]
+
+    assert abs(opening(depth=0.012) - 0.012) < 0.001
+    assert opening(depth=0.026) < 0.002
+
+
+def test_panda_gripper_closes_on_table():
+    """
+    The fingers slide, and do not stick, when the gripper closes while the hand presses them on a table with 30 N
+    """
+    gripper = PandaGripper()
+    root = ET.fromstring(gripper.get_xml())
+    root.find("./worldbody/body").insert(0, new_joint(name="hand", type="slide", axis="0 0 1", damping="1000"))
+    table = {"type": "box", "size": "0.2 0.2 0.05", "pos": "0 0 0.1634", "friction": "1 0.005 0.0001"}
+    ET.SubElement(root.find("worldbody"), "geom", table)
+    ET.SubElement(root, "option", gravity="0 0 0", cone="elliptic", impratio="20")
+    model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
+    data = mujoco.MjData(model)
+    fingers = [model.joint(name).qposadr[0] for name in gripper.joints]
+    data.qpos[fingers] = [0.04, -0.04]
+    data.ctrl[:] = [0.04, -0.04]
+    data.joint("hand").qfrc_applied[0] = 30
+    mujoco.mj_step(model, data, 250)
+    data.ctrl[:] = 0
+    mujoco.mj_step(model, data, 1000)
+    assert data.ncon > 0
+    assert data.qpos[fingers[0]] - data.qpos[fingers[1]] < 0.06
+
+
+def test_panda_gripper_grip_site():
+    """
+    The grip site is the centre of the fingertips (Franka's hand_tcp frame)
+    """
+    gripper = PandaGripper()
+    model = mujoco.MjModel.from_xml_string(gripper.get_xml())
+    data = mujoco.MjData(model)
+    mujoco.mj_forward(model, data)
+    pads = [name for side in ("left", "right") for name in gripper.important_geoms[side + "_fingerpad"]]
+    center = np.mean([data.geom(name).xpos for name in pads], axis=0)
+    np.testing.assert_allclose(data.site(gripper.important_sites["grip_site"]).xpos, center, atol=5e-4)
+
+
+def test_panda_gripper_old_model():
+    """
+    A model saved before the fingers had several collision geoms (e.g. of a recorded demonstration) can still be loaded
+    """
+    env = robosuite.make(
+        "Lift", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, hard_reset=False
+    )
+    root = ET.fromstring(env.sim.model.get_xml())
+    for body in root.iter("body"):
+        for geom in body.findall("geom"):
+            if geom.get("name", "").endswith(("_slide_collision", "_bend_collision", "_pad2_collision")):
+                body.remove(geom)
+    env.reset_from_xml_string(ET.tostring(root, encoding="unicode"))
+    assert "gripper0_right_finger1_pad2_collision" not in env.sim.model.geom_names
+    env.step(np.zeros(env.action_dim))
+    env.close()
+
+
 if __name__ == "__main__":
     panda_gripper_tester(True, 20, True)
     panda_gripper_tester(True, 20, True)
```
`finger.stl` stays in the repository although no model uses it now: models saved with recorded demonstrations name that file.

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit. Issues and pull requests searched for "panda finger", "fingertip", "gripper collision mesh", "hand_tcp" and "0.0584": none reports the finger's shape or mount.
Merges tried with `merge_prs.py`, which also resolves the conflicts and runs `tests/test_grippers` with the new tests of both sides:
- open PR https://github.com/ARISE-Initiative/robosuite/pull/855 | `panda_gripper.xml` | conflicts there (fingertip inertia, next to the pad) | resolved with this fix's shapes and 855's inertia: 11 pass
- open PR https://github.com/ARISE-Initiative/robosuite/pull/878 | `panda_gripper.xml` | conflicts there (inertias) | resolved with this fix's shapes and 878's inertias: 11 pass
- open PR https://github.com/ARISE-Initiative/robosuite/pull/888 | `panda_gripper.xml` | conflicts there (torsional friction of the pad) | resolved with this fix's shapes and 888's friction on all four tip geoms: 11 pass
- open PR https://github.com/ARISE-Initiative/robosuite/pull/892 | `panda_gripper.xml` | merges cleanly | 15 pass
- open PR https://github.com/ARISE-Initiative/robosuite/pull/893 | `panda_gripper.xml`, `panda_gripper.py`, `test_panda_gripper.py` | conflicts in the test file only (both add imports and tests) | both kept: 12 pass
- open PR https://github.com/ARISE-Initiative/robosuite/pull/904 | `panda_gripper.xml`, `test_panda_gripper.py` | conflicts in the test file only (both add imports and tests) | both kept: 14 pass

The list comes from `gh pr list` filtered on the two gripper files and the test file. `task.py` was checked separately: no open pull request changes it.
The fix of this workspace that is sent, open_cabinet-F01, is in robocasa: no common file.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/open_cabinet-F02 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY --split file --jobs 2`: before 260 passed, 61 skipped, 1 failed; after 264 passed, 61 skipped, 1 failed. The only changes are the four new tests. The failure is on both sides (`test_basic_controller_predefined_robots[None-GR1FixedLowerBody]`).
New, in `tests/test_grippers/test_panda_gripper.py`:
- `test_panda_gripper_closes_behind_bar`: pinches a 12 mm bar between the tips, closes behind one 26 mm deep. Fails on the old code.
- `test_panda_gripper_closes_on_table`: the hand presses the open fingers on a table with 30 N and closes; they must slide. Passes on the old code and with this fix, fails without the end plates.
- `test_panda_gripper_grip_site`: the grip site is the centre of the tips. Fails on the old code.
- `test_panda_gripper_old_model`: a model without the new geoms loads. Passes on the old code, which has no such geoms; fails with the new gripper and the old `task.py`.

Style: black 22.10.0 and isort 5.13.2 (the versions of `.pre-commit-config.yaml`): clean.

## generality
Where it occurs: wherever `PandaGripper` is used. It is the default of `Panda` and, through it, of `PandaOmron`; no other model file uses `finger.stl` (`grep` over robosuite and robocasa).

**Grasping with the Panda** (`picks.sh`, `evidence/picks.txt`): a scripted hand grasps, lifts and shakes the objects of eight tasks, 20 seeds each.
| task | held as is | held with the fix | median slip as is / fix, mm |
|---|---|---|---|
| Lift | 20 | 20 | 0.5 / 0.5 |
| Stack | 19 | 18 | 0.3 / 0.3 |
| PickPlaceMilk | 19 | 19 | 10.4 / 9.1 |
| PickPlaceBread | 19 | 20 | 0.3 / 0.8 |
| PickPlaceCereal | 15 | 15 | 16.2 / 12.7 |
| PickPlaceCan | 20 | 20 | 1.9 / 0.5 |
| NutAssemblySquare | 19 | 20 | 0.9 / 0.8 |
| NutAssemblyRound | 20 | 20 | 8.2 / 7.3 |
| all | 151 of 160 | 152 of 160 | |

On 20 more seeds (20 to 39) of the first six tasks: 112 of 120 as is, 114 with the fix. Grasps aimed low, near the table: `## correctness`, "Fingers on a table".

**Random actions** (`env_survey.py`, one seed, 80 control steps): Lift, Stack, Door, ToolHang, NutAssembly, PickPlace, TwoArmLift, TwoArmHandover, TwoArmTransport and Lift with PandaOmron run with the same largest joint speed to 0.1, no solver warnings and no finger contact at reset.

**Where it does not occur**, trajectories are bit-identical (same script, state hashes): Wipe and TwoArmPegInHole with Panda (other grippers), Lift with Sawyer, UR5e, Kinova3, IIWA, Jaco, Baxter, PandaDexRH, Tiago and XArm7, TwoArmLift with Sawyer and UR5e.

**Other grippers.** `gripper_fill.py` compares contact shape and drawn shape by rays (`evidence/gripper_fill.json`). On parts of the Rethink, Robotiq 140, Robotiq three-finger, Jaco, BD, Inspire and Fourier grippers the contact shape also stands more than 5 mm in front of the drawn one; XArm7 does not. It is a rough measure: seen from the end of the finger it still flags the corrected Panda, and it does not say whether a grasp changes. Robotiq 85 could not be measured (its file does not compile alone). They are not corrected here: each needs its own maker's data, and the case did not examine them.

**Models saved before the fix.** They keep their old fingers.
- Lift (`old_model.py`): a model saved by the old code gives the same state hash over 2500 steps in the old and in the fixed code (f1f656dd4b1c).
- RoboCasa kitchens (`replay_kitchen.py`), through RoboCasa's own `playback_dataset.reset_to` with the episode's metadata, as its datasets are replayed: OpenDrawer, PickPlaceCounterToCabinet and CloseFridge, saved by the old code, load in the fixed code and replay bit-identically (d3cace1e759b, 54efb46757b6, 15244f08e3b1; 300 physics steps, then 20 control steps).
- **Limit:** a kitchen given directly to `reset_from_xml_string` without the metadata loads in 1.8 s in the old code (OpenDrawer) and had not loaded after 90 s in the fixed code. Without the metadata RoboCasa looks for a free place for the robot (`set_robot_base`). Its collision check, `detect_robot_collision` (`robocasa/utils/env_utils.py:1515`), keeps the robot's geom ids of the model built by the new code; in the old model the same ids are other geoms, so it always sees a collision. Any change of the number of geoms does this; the cure belongs in RoboCasa (forget the ids when a model is loaded) and is not part of this fix. `reset_to` without the metadata fails on both versions: it builds another random kitchen first.
- Not tested with a published dataset file.

## cost
`python3 pjl/cost.py`, command in `runs/cost.sh`, with nothing else running. The side without the fix is the case's base. Scene episodes run with their early end switched off, so that both sides simulate the same number of steps. The finger is corrected in all seven environments: in the scene and the three grasp tasks it touches objects, in the two other kitchens it moves at random. Where the gripper is another one, the simulated work is bit-identical (`## generality`).

pass: run time +0.4 % (98 % interval -0.1 to +1.1 %, limit 5 %) over 7 environments, 42 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 3.04 | 3.01 | -0.1 % | 2185 | 2186 |
| scene pretrain | 3 | 4.46 | 4.66 | +0.8 % | 2461 | 2462 |
| OpenDrawer | 3 | 1.52 | 1.52 | +0.3 % | 2420 | 2422 |
| PickPlaceCounterToCabinet | 3 | 1.24 | 1.24 | +0.2 % | 2327 | 2326 |
| Lift (grasp) | 3 | 0.42 | 0.43 | +2.1 % | 832 | 830 |
| PickPlaceCan (grasp) | 3 | 0.58 | 0.57 | -2.1 % | 820 | 819 |
| NutAssemblyRound (grasp) | 3 | 0.53 | 0.54 | +0.7 % | 822 | 820 |

No environment stayed `open`. Peak memory is equal within 2 MB. The extra geoms cost no measurable time: boxes are cheap, and most finger geoms are far from any object.

## correctness
**Key measurement**, target seed 18 (`runs/key_fixed`, `evidence/run_grip.json`, `evidence/run_contacts.json`):
| at 6.9 s | as is | fixed | case's correction |
|---|---|---|---|
| opening of the closed fingers, mm | 24.3 | 14.7 | 14.6 |
| bar from the fingers' end, mm | 23.8 | 32.3 | 31.9 |
| task | success | failure | failure |

As is, the fingers stand on the sides of the 23.4 mm bar. With the fix they close behind it and stay hooked, and the recorded motion pulls the door shut again.

**Gripper alone**, no arm or recording (`hand_shapes.py`, `evidence/hand_shapes.json`):
| | as is | flat tip | fixed | case's correction |
|---|---|---|---|---|
| opening on the handle bar, 26 mm deep, mm | 24.35 | 7.87 | 7.87 | 6.86 |
| opening on an 11.8 mm round bar, 26 mm deep, mm | 10.56 | 0.97 | 0.97 | 0.97 |
| inner surface from the grip plane at 27 mm, mm | 0.93 | 12.64 | 12.64 | 12.70 |
| force that pulls out an 11.8 mm bar gripped at the centre of the tip, N | 26.4 | 25.1 | 42.6 | 42.5 |
| the same with pad friction 0.85 (estimate), N | 12.4 | 11.6 | 25.9 | 25.9 |

The 1 mm between 7.87 and 6.86 is the difference between Franka's oblique box and the drawn finger.
The tip: 18 x 18 mm, grooves 1.95 mm deep and 110 degrees wide (half width 1.95 tan 55 = 2.785 mm) [case S1]. Mount 58.4 mm, boxes and TCP 103.4 mm [case S2]; 58.4 + 45 mm (the centre of the tip) is the same 103.4 mm. Before, the grip site was 3.6 mm beyond the centre of the pad.

**Fingers on a table.** As is, the metal wedge (friction 1) reaches beyond the pad and touches the table. The corrected finger ends with its tip (friction 2), and in the first version of this fix the fingers stuck there and did not close. Each finger now ends with a 1 mm metal plate, 18 x 12 mm, with the metal finger's friction and softness. It stands out 0.5 mm and starts 3 mm behind the inner surface, so it touches a table first and not a gripped object.
Gripper alone, pressed on a table with friction 1, opening 2 s after the command to close (`press_table.py`, `evidence/press_table.txt`):
| hand presses with | as is | first version | fix |
|---|---|---|---|
| 20 N | 20.0 mm | 78.6 mm | 20.4 mm |
| 30 N | 29.5 mm | 78.6 mm | 30.6 mm |
| 35 N | 35.3 mm | 78.6 mm | 36.3 mm |
| 40 N | 77.4 mm | 78.6 mm | 79.1 mm |

At 40 N the old fingers stick as well. With the motors of pull request 893 the fix also follows the old fingers. A plate that stands out only 0.2 mm is pressed in until the tips touch, and sticks at 35 N; from 0.4 to 1.0 mm the result does not change (`runs/ret/press_up.py`).

Scripted grasps of low objects, aimed at the object's grasp point and below it (`low_grasps.sh`, `evidence/low_grasps.md`); held as is / first version / **with the fix**:
| object (grasps per cell) | at the point | 2 mm low | 4 mm low | 6 mm low | 8 mm low | 10 mm low |
|---|---|---|---|---|---|---|
| square nut (24) | 22 / 24 / **24** | 22 / 24 / **24** | 22 / 20 / **23** | 23 / 2 / **20** | 17 / 1 / **17** | 11 / 2 / **14** |
| round nut (12) | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 8 / **12** | 12 / 8 / **12** | 10 / 11 / **10** | 3 / 12 / **11** |
| plate (12) | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 1 / **12** | 12 / 0 / **12** | 12 / 0 / **12** |
| ToolHang frame (12) | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 12 / **12** | 12 / 0 / **12** | 12 / 0 / **12** |

On 48 more seeds the square nut is held 43 times as is and 44 with the fix at 6 mm low; 45 and 46 at 5 mm, 40 and 41 at 7 mm.

NutAssembly aims at the handle. The plate is the cube of Lift made 40 x 40 x 20 mm. The frame is gripped at its own handle. ToolHang's tool is held in all 72 grasps in every version.
The Reviewer's ToolHang frame grasp aims at the frame's body origin: 24 of 72 held as is over the six heights, 5 with the first version, 9 with the fix. There the nearest part of the frame is 37 mm from the aim (`runs/ret/aim.py`, 12 seeds), at the edge of the open hand, so this is no test of a grasp. On the frame's own handle nothing is lost.

**Why not simply tip friction 1.** It also stops the sticking (`evidence/low_grasps.md`) and is nearer to the real value (the case estimates 0.85). But MuJoCo takes the larger friction of the two touching parts and the cabinet handles have 1, so it halves every grip on a handle. On the doors as RoboCasa has them today (without F01), target 0-15 and pretrain 0-9, 26 of 26 succeed as is; the first version changes 6 results, tip friction 1 changes 15, the fix 5 (`evidence/without_f01.md`). With F01, on all 78 seeds, it changes 14 (`evidence/flips_tip_friction_1.md`). That is a second change of the gripper, not needed for the finger's shape and not examined by the case. So the friction values stay as they are.

**Flip test with the real fix**, all 78 seeds (`evidence/flips.md`; the as-is and harmless runs are kept ones from earlier roles): "20 of 78 results change (18 success to failure, 2 failure to success); a harmless change flips 4 of 156: flips". By third: first 9 of 26 (harmless 2 of 52), the Investigator's 5 of 26 (0 of 52), the Judge's 6 of 26 (2 of 52). These seeds were used before, so this is no new independent test. The case's correction changed 28 of 78.

**What changes for users**
- At the same arm pose the fingertips, drawn and in contact, are about 6 mm further from the flange, and the grip site 6.4 mm. Controllers that aim the grip site still put the fingertips on the target.
- With closed fingers the joints read about 0.5 mm more per finger on the same object, because the old pads overlapped by 0.5 mm each.
- Masses, joints, motors, friction values and contact softness are unchanged. The metal end plate stands out 0.5 mm, so the end of the finger is at 54.5 mm instead of the real 54 mm. The real hand has no such plate: it stands for a tip that slides on a table, which one friction value per contact part cannot give together with the old grip.

**Not real, before and after:** pad friction 2, and an arm that keeps pulling while hooked (up to 2899 N in the key run; a real arm would stop). **Simplified:** the tip's 5 mm corner radii are left square.

## interactions
open_cabinet-F01 (cabinet door hinges) is approved and in robocasa; here it acts through its stand-in in `base.diff`. No shared code.
- This case with `--base pjl/fixes/open_cabinet-F02/current.diff`: target seed 18 gives the same state hash as with `--diff fix.diff` (22864736708f), and fails.
- F01's door without robot, in the new current version (`door_alone_fix.py`, `evidence/door_alone.json`): 4.01 and 1.69 N m at 4 and 20 degrees, mass 6.38 kg, shuts from 5 to 22 degrees, stays from 25. The same as in F01 (not run again after the return: no gripper takes part).
- F01's key episode, pretrain seed 3, comes out differently: with F01 alone the right door is left at 5 degrees and shuts, and the task fails. With both fixes the hand carries that door to 27 degrees; it settles at 24, where the spring no longer shuts it, and the task succeeds (`runs/r01_current`). The spring is unchanged; the grip lasts longer.
- F01 still decides results on top of this fix: 8 of 26 change (6 success to failure, 2 failure to success) on target 0-15 and pretrain 0-9 (`evidence/f01_on_f02.md`; no harmless control was run there).

## video
`evidence/key.mp4`: as is | fixed, target seed 18, camera top, from 5.0 s, as in the case. It ends at 12.45 s, when the shorter run ends. The door shuts inside the video: 5.5 degrees at 11.5 s, below 1 degree from 11.6 s.
`$VIDEO pjl/cases/open_cabinet-R02/runs/as_is pjl/fixes/open_cabinet-F02/runs/key_fixed --out pjl/fixes/open_cabinet-F02/evidence/key.mp4 --cam top --t0 5 --t1 14.2 --labels "as is" "fixed"`

## balance
No option, flag or gate. Each finger has eight geoms instead of two:
- Three boxes for the metal finger. They are the maker's own, and boxes need no mesh file.
- Four pieces for the tip, because a grooved surface is not convex. One mesh of 12 points is turned four times. A single flat box is simpler and closes behind a handle equally well, but holds a round bar at the centre of the tip with 25.1 N instead of 42.6 N. On all 78 seeds, without the end plate, the flat tip changed 19 results and an earlier grooved version 27 (`evidence/designs.md`). The grooves are a kept part of the case and cost no measurable time.
- One metal plate at the end, because without it the fingers stick to a table (`## correctness`, "Fingers on a table"). A lower tip friction would need no geom but weakens every grip.
- Three lines in `task.py`, needed so that old saved models load (`test_panda_gripper_old_model`).

## pr_text
Give the Panda gripper the bent fingers and grooved tips of the real hand

**What is wrong**

The fingers of `PandaGripper` are drawn bent, as on the real Franka Hand, but they collide as solid wedges:

- The hollow behind the fingertip is filled. 27 mm along the finger the contact surface is 0.9 mm from the grip plane; on the real finger it is about 12.7 mm. So the gripper can only pinch a handle that the real fingers close behind.
- The pad is a flat 16 x 16 mm box, 33 to 49 mm along the finger. The real tip is 18 x 18 mm, at 36 to 54 mm, with two crossed V grooves.
- The fingers are mounted 52.4 mm from the flange instead of 58.4 mm.

The gripper alone, closing on a fixed 23.4 mm wide bar 26 mm from the end of the fingers, stops at 24.4 mm. With this change it closes to 7.9 mm.

**What this changes**

- Each metal finger collides as the three boxes of Franka's own description ([`franka_hand.xacro`](https://github.com/frankaemika/franka_ros/blob/develop/franka_description/robots/common/franka_hand.xacro)), and is mounted at 58.4 mm.
- The fingertip follows the [product manual](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf) (Figures 5.6 and 5.7): one small convex mesh, used four times. The grooves hold a 12 mm round bar at the centre of the tip with 43 N instead of 25 N for a flat tip.
- A 1 mm metal plate closes the end of each finger and stands out 0.5 mm. The real hand has no such plate; it keeps the contact with a table as it was. Before, the metal wedge (friction 1) reached beyond the pad and touched the table. Without the plate the tips (friction 2) would touch it, stick there, and the gripper would not close: of 24 square nuts grasped 6 mm too low, 2 were held, against 20 with the plate and 23 before this PR.
- The grip site moves with the fingers, from 97 to 103.4 mm. That is Franka's `hand_tcp` and the centre of the fingertips.
- `left_finger`, `right_finger` and the two `fingerpad` groups list the new geoms. The old geom names still exist.
- `Task.generate_id_mappings` skips geoms that a loaded model does not have. Without this, models saved before the change could not be loaded.

Friction values, contact softness, masses, joints and motors are unchanged.

**Effect**

Scripted grasps in eight tasks (Lift, Stack, four PickPlace, two NutAssembly; 20 seeds each) hold in 152 of 160 cases; before, 151. Aimed 2 to 10 mm too low, so that the fingers press on the table, two nuts, a flat plate and the handle of the ToolHang frame are held in 275 of 300 grasps; before, 264.

I also replayed published RoboCasa `OpenCabinet` demonstrations and counted how many change result, against a harmless change of the old fingers (pad size 5 %, mount 1 mm):

| Demonstrations | Correction | Results that change | Harmless change |
|---|---|---|---|
| 78, target and pretrain | this PR | 20 (18 success to failure, 2 failure to success) | 4 of 156 |
| first unused set, 26 | prototype | 8 (7 success to failure, 1 failure to success) | 0 of 52 |
| second unused set, 26 | prototype | 9 (8 success to failure, 1 failure to success) | 2 of 52 |
| first set and the 26 used to settle the prototype | prototype | 19 (17 success to failure, 2 failure to success) | 2 of 104 |

The 78 include all the other sets. The prototype had the same mount and tip, with meshes instead of boxes for the metal finger. This PR changes fewer results than the prototype: 5 of 26 in the first set and 6 of 26 in the second.

The same test with other settings of the hand, prototype only:

| Setting | Demonstrations | Results that change | Harmless change |
|---|---|---|---|
| 30 N grip, pad friction 0.85 | first set | 5 (4 success to failure, 1 failure to success) | 1 of 52 |
| 70 N grip, pad friction 0.85 | first set | 7 (6 success to failure, 1 failure to success) | 0 of 52 |
| with #892 | first set | 6 (4 success to failure, 2 failure to success) | 0 of 52 |
| with #892 | second set | 10 (9 success to failure, 1 failure to success) | 2 of 52 |
| with #893 | first set | 3 (2 success to failure, 1 failure to success), unclear | 3 of 52 |
| with #893 | second set | 4 (3 success to failure, 1 failure to success), unclear | 2 of 52 |
| with #893 | first set and the 26 before it | 6 (4 success to failure, 2 failure to success), unclear | 5 of 104 |

So with #893 the effect on this task is not clearly above a harmless change; the gripper alone still closes differently (24.3 mm before, 6.3 mm with the prototype). The demonstrations were recorded with the old fingers and a replay does not react, so these numbers show that recorded motions no longer fit, not that a policy would fail. All replays also had more realistic cabinet hinges, a change proposed separately to RoboCasa.

**Compatibility**

- At the same arm pose the fingertips are 6 mm further from the flange and the grip site (`eef_pos`) 6.4 mm. New rollouts will differ from existing demonstrations.
- A model saved before this change still loads, keeps its old fingers and replays bit-identically: tested in Lift and, through RoboCasa's `reset_to` with the episode's metadata, in three RoboCasa kitchens. `finger.stl` stays for that reason.
- Limit: a saved RoboCasa kitchen given directly to `reset_from_xml_string` without the episode's metadata no longer finishes loading. RoboCasa then searches a free place for the robot with the geom ids of the newly built model (`detect_robot_collision` in `robocasa/utils/env_utils.py`), which are other geoms in the old one. This needs a change in RoboCasa.
- Other grippers: bit-identical.
- Run time: +0.4 % over seven environments (98 % interval -0.1 to +1.1 %); memory unchanged.

**Merging**

- #892 merges cleanly.
- #855, #878 and #888 conflict in `panda_gripper.xml`, because they change lines next to or in the old pad. The one merged second should keep this PR's shapes, with the inertias of #855 or #878; #888's torsional friction then goes on all four tip geoms of each finger.
- #893 and #904 conflict only in `test_panda_gripper.py`: keep the imports and tests of both.

I merged each of them this way; all gripper tests pass.

**Tests**

Four new tests: the fingers close behind a bar, the grip site is the centre of the tips, the fingers still close when pressed on a table, and a model without the new geoms loads. The first two fail without the change; the third fails without the end plates.


## review_answers
1 | Removed. Each finger now ends with a thin metal plate that stands out 0.5 mm, so a table touches metal (friction 1) again and not the tip (friction 2); the friction values stay. Gripper alone under 20 to 40 N: closes as the old one did. Low grasps of a square and a round nut, a plate and the ToolHang frame's handle, 2 to 10 mm low: 275 of 300 held, as is 264, first version 161. Tip friction 1 was tested and not chosen: it halves every grip on a handle and changes 15 of 26 results on RoboCasa's present doors, where the fix changes 5. Key run, 78 flip seeds, tests, merges, grasps, interactions, cost and video were made again. The PR text names the plate. ToolHang frame of your remark: its aim is 37 mm from any part of the frame; on the frame's own handle nothing is lost | `## correctness` "Fingers on a table" and "Why not simply tip friction 1", `evidence/low_grasps.md`, `evidence/without_f01.md`, `press_table.py`, `low_grasps.sh`, new test `test_panda_gripper_closes_on_table`
2 | Corrected: the door shuts inside the video, which was made again with the changed fix | `## video`
3 | Confirmed: three kitchens replay bit-identically through `reset_to` with the metadata; the same kitchen given directly to `reset_from_xml_string` without it loads in 1.8 s in the old code and had not loaded after 90 s in the new. The limit is in the PR text under Compatibility | `## generality` "Models saved before the fix", `replay_kitchen.py`, `runs/ret/replay.txt`, `runs/ret/replay_final.txt`, `runs/ret/direct.txt`, `runs/ret/direct_final.txt`
