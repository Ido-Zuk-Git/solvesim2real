# Fix open_cabinet-F01

## case
open_cabinet-R01. Kept parts, all covered by this fix:
- P1: the hinge has no closing torque and no dry friction, only damping of 2 N m s/rad.
- P2: the door collides with the carcass it hangs on (up to 1.89 mm of overlap between 5 and 45 degrees).
- P3: a door weighs 0.05 to 0.36 kg instead of 2 to 10 kg.

Base decision: BASE yes. The demo was the starting point: same friction (0.56 N m), damping (0.3 N m s/rad), board weight (12.6 kg/m^2) and excluded contact. Changed: it is now in robocasa and not in robosuite, the spring is part of the model (no code runs during a step), and its 15-point torque table became a clamped straight line with three numbers.
`ruling.md` lists no `minor:` correction, so the case's page is unchanged.

## level
Cause: robocasa's own description of a hinged cabinet: two model files (`cabinet_hinge.xml`, `cabinet_single.xml`) and the class that sizes them (`cabinets.py`). Every hinged cabinet of every kitchen is made there.
- engine | make parent and child exempt from contact although welded to the world, or give joints a nonlinear spring | not acceptable: the first is documented, intended behaviour [case S6], the second is not needed, MuJoCo 3.3.1 can express the spring with an actuator | not chosen
- simulator core (robosuite) | merge actuators and contacts of every object in `Task.merge_objects` | feasible, but it would also switch on the motors that robocasa's blenders and other fixtures carry in their files and that are dropped today (found with `grep -rlE "<(actuator|contact)" .../assets/fixtures`) | not chosen; `kitchen.py` adds those of the cabinets only
- model defaults (robocasa's hinged cabinet) | friction, damping and spring in the two model files; weight and contact exclusion where the door is made | feasible | **chosen**: the cause is here, and every hinged cabinet gets it without a setting
- special case | set the values per task, or apply the torque from `update_state` | feasible; that torque would change only once per control step (50 ms) and would be missing from saved models | not chosen

Parameter rule: hinge damping, friction and panel weight are values of this one kind of fixture, not global options. They apply automatically to every hinged cabinet door and to nothing else (`## generality`).

Why an actuator for the spring: a real hinge pulls hardest near shut and not at all when wide open. The `stiffness` of a MuJoCo joint gives a torque that only grows with the angle, so a door that shuts from 5 degrees would shut from 90 too. A `general` actuator with zero gain, an affine bias and a force range gives min(3.4, 10.3 (0.453 - angle)) N m, never negative. It ignores its control input, so no action can drive it.
Why an exclusion and not another pivot: a concealed hinge moves the door outwards while it turns, which one fixed pivot cannot do. Moving the pivot would change the path of the handle in every kitchen and make recorded door angles mean something else.

## patch
Branch `pjl/open_cabinet-F01` in `pjl/fixes/runs/robocasa`, commit 39d8278856ed3b32c3a04845f17b3fe3739d64c6, based on robocasa's pinned commit 8471065f52d088a0070d310c0d6ed599d099089e, which is still the upstream head. No git identity on this machine: the author is a placeholder and must be set before anything is pushed.
The patch is `send.diff`, what the pull request changes:
```diff
diff --git a/robocasa/environments/kitchen/kitchen.py b/robocasa/environments/kitchen/kitchen.py
index f7f5093..3db4b96 100644
--- a/robocasa/environments/kitchen/kitchen.py
+++ b/robocasa/environments/kitchen/kitchen.py
@@ -639,6 +639,12 @@ class Kitchen(ManipulationEnv, metaclass=KitchenEnvMeta):
             enable_multiccd=True,
             enable_sleeping_islands=False,
         )
+        # the task merges only the bodies and assets of its objects: add the door springs
+        # and the door/carcass contact exclusions of the cabinets
+        for fxtr in self.fixtures.values():
+            if isinstance(fxtr, Cabinet):
+                self.model.actuator.extend(fxtr.actuator)
+                self.model.contact.extend(fxtr.contact)
 
     def _load_model(self, attempt_num=1):
         """
diff --git a/robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml b/robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml
index 57aab60..fadb2c8 100644
--- a/robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml
+++ b/robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml
@@ -20,7 +20,7 @@
         <geom pos="0.38 0 0" size="0.02 0.3 0.3" type="box" material="mat" class="cab" name="right"/>
         <geom pos="-0.38 0 0" size="0.02 0.3 0.3" type="box" material="mat" class="cab" name="left"/>
         <body name="hingeleftdoor" pos="-0.38 -0.32 0">
-          <joint axis="0 0 1" name="leftdoorhinge" limited="true" range="-1.57 0" damping="2"/>
+          <joint axis="0 0 1" name="leftdoorhinge" limited="true" range="-1.57 0" damping="0.3" frictionloss="0.56"/>
           <!-- <geom pos="0.184 -.005 0" size="0.193 0.3 0.02" type="box" material="cabinet_wood_uniform"  class="cab" name="door_left" euler="1.57 0 0"/> -->
           <site rgba="1 0 0 0" size="0.005" pos="-0.25 -0.20 0" name="leftdoor_p1"/>
           <site rgba="0 1 0 0" size="0.005" pos="-0.20 -0.20 0" name="leftdoor_p2"/>
@@ -28,7 +28,7 @@
         </body>
         <body name="hingerightdoor" pos="0.38 -0.32 0">
           <!-- <site rgba="1 1 1 1" size="0.2" pos="0.38 -0.32 0"/> -->
-          <joint axis="0 0 1" name="rightdoorhinge" limited="true" range="0 1.57" damping="2"/>
+          <joint axis="0 0 1" name="rightdoorhinge" limited="true" range="0 1.57" damping="0.3" frictionloss="0.56"/>
           <!-- <geom pos="-0.185 -.005 0" size="0.193 0.3 0.02" type="box" material="cabinet_wood_uniform" class="cab" name="door_right" euler="1.57 0 0"/> -->
           <site rgba="1 0 0 0" size="0.005" pos="0.25 -0.20 0" name="rightdoor_p1"/>
           <site rgba="0 1 0 0" size="0.005" pos="0.20 -0.20 0" name="rightdoor_p2"/>
@@ -39,4 +39,10 @@
       </body>
     </body>
   </worldbody>
+  <!-- closing spring of the hinge: 3.4 N m near shut, falling to 0 at 26 degrees open. Fitted to the force that opens a real
+       cabinet door (Jain et al., "The Complex Structure of Simple Devices", BioRob 2010). gear: the opening direction -->
+  <actuator>
+    <general name="leftdoorspring" joint="leftdoorhinge" gear="-1" gainprm="0" biastype="affine" biasprm="-4.67 10.3 0" forcerange="-3.4 0"/>
+    <general name="rightdoorspring" joint="rightdoorhinge" gear="1" gainprm="0" biastype="affine" biasprm="-4.67 10.3 0" forcerange="-3.4 0"/>
+  </actuator>
 </mujoco>
diff --git a/robocasa/models/assets/fixtures/cabinets/cabinet_single.xml b/robocasa/models/assets/fixtures/cabinets/cabinet_single.xml
index 4359060..f9661f4 100644
--- a/robocasa/models/assets/fixtures/cabinets/cabinet_single.xml
+++ b/robocasa/models/assets/fixtures/cabinets/cabinet_single.xml
@@ -21,7 +21,7 @@
         <geom pos="0.20 0 0" size="0.02 0.3 0.3" type="box" mass=".2" material="mat" class="cab" name="right"/>
         <geom pos="-0.20 0 0" size="0.02 0.3 0.3" type="box" mass=".2" material="mat" class="cab" name="left"/>
         <body name="hingedoor" pos="0.20 -0.32 0">
-          <joint axis="0 0 1" name="doorhinge" limited="true" range="0 1.57" damping="2"/>
+          <joint axis="0 0 1" name="doorhinge" limited="true" range="0 1.57" damping="0.3" frictionloss="0.56"/>
           <site rgba="1 0 0 0" size="0.005" pos="0.0 -0.20 0" name="door_p1"/>
           <site rgba="0 1 0 0" size="0.005" pos="0.05 -0.20 0" name="door_p2"/>
           <site rgba="0 0 1 0" size="0.005" pos="0.0 -0.20 0.05" name="door_p3"/>
@@ -31,4 +31,9 @@
       </body>
     </body>
   </worldbody>
+  <!-- closing spring of the hinge: 3.4 N m near shut, falling to 0 at 26 degrees open. Fitted to the force that opens a real
+       cabinet door (Jain et al., "The Complex Structure of Simple Devices", BioRob 2010). gear: the opening direction -->
+  <actuator>
+    <general name="doorspring" joint="doorhinge" gear="1" gainprm="0" biastype="affine" biasprm="-4.67 10.3 0" forcerange="-3.4 0"/>
+  </actuator>
 </mujoco>
diff --git a/robocasa/models/fixtures/cabinets.py b/robocasa/models/fixtures/cabinets.py
index 268fee2..9828f26 100644
--- a/robocasa/models/fixtures/cabinets.py
+++ b/robocasa/models/fixtures/cabinets.py
@@ -81,6 +81,10 @@ VISUAL_MESH_PANEL_PATH_REG = {
 }
 
 
+# kg/m^2, fibreboard of 16 to 18 mm
+DOOR_AREAL_DENSITY = 12.6
+
+
 class Cabinet(ProcGenFixture):
     """
     Cabinet class. Procedurally defined with primitive geoms
@@ -234,6 +238,8 @@ class Cabinet(ProcGenFixture):
 
             door_name (str): name of the door
 
+        Returns:
+            ET.Element: body element of the door
         """
         if self.panel_type == "slab" or self.panel_type is None:
             panel_class = SlabCabinetPanel
@@ -277,6 +283,37 @@ class Cabinet(ProcGenFixture):
 
         self.merge_assets(door)
         parent_body.append(door_elem)
+        return door_elem
+
+    def _add_hinged_door(self, w, h, th, pos, parent_body, **kwargs):
+        """
+        Places a door that swings on a hinge. It has the weight of a wooden board and does not collide with the
+        cabinet it hangs on: a real hinge swings the door clear of it, a fixed pivot turns the door's edge into it
+
+        Args:
+            see _add_door
+        """
+        door_elem = self._add_door(w, h, th, pos, parent_body, **kwargs)
+
+        mass = DOOR_AREAL_DENSITY * w * h
+        inertia = (
+            mass / 12 * np.array([th**2 + h**2, w**2 + h**2, w**2 + th**2])
+        )
+        ET.SubElement(
+            door_elem,
+            "inertial",
+            pos=a2s(np.array(pos) - s2a(door_elem.get("pos"))),
+            mass=str(mass),
+            diaginertia=a2s(inertia),
+        )
+
+        for body in parent_body.iter("body"):
+            ET.SubElement(
+                self.contact,
+                "exclude",
+                body1=self._obj.get("name"),
+                body2=body.get("name"),
+            )
 
     def _add_levels(self, num_levels, upper_level_indent=0.005):
         """
@@ -437,6 +474,7 @@ class SingleCabinet(Cabinet):
         else:
             joints["doorhinge"].set("pos", a2s([-x + th, -y, 0]))
             joints["doorhinge"].set("range", a2s([-1.57, 0]))
+            self.actuator.find("general").set("gear", "-1")
 
         # create door
         door_pos = [0, -y + th, 0]
@@ -444,7 +482,7 @@ class SingleCabinet(Cabinet):
         handle_hpos = "right" if self.orientation == "left" else "left"
         handle_vpos = self.panel_config.get("handle_vpos", "bottom")
 
-        self._add_door(
+        self._add_hinged_door(
             w=x * 2,
             h=z * 2,
             th=th * 2,
@@ -580,7 +618,7 @@ class HingeCabinet(Cabinet):
         handle_vpos = self.panel_config.get("handle_vpos", "bottom")
 
         for side in ["left", "right"]:
-            self._add_door(
+            self._add_hinged_door(
                 w=x,
                 h=z * 2,
                 th=th * 2,
diff --git a/tests/test_cabinet_doors.py b/tests/test_cabinet_doors.py
new file mode 100644
index 0000000..3acf3fe
--- /dev/null
+++ b/tests/test_cabinet_doors.py
@@ -0,0 +1,77 @@
+import unittest
+
+import mujoco
+import numpy as np
+import robosuite
+
+from robocasa.models.fixtures import HingeCabinet, SingleCabinet
+
+
+class TestCabinetDoors(unittest.TestCase):
+    @classmethod
+    def setUpClass(cls):
+        cls.env = robosuite.make(
+            "Kitchen",
+            robots="PandaOmron",
+            layout_ids=2,
+            style_ids=2,
+            has_renderer=False,
+            has_offscreen_renderer=False,
+            use_camera_obs=False,
+            seed=0,
+        )
+        cls.env.reset()
+        cls.model = cls.env.sim.model._model
+        cls.cabinets = [
+            fxtr
+            for fxtr in cls.env.fixtures.values()
+            if isinstance(fxtr, (SingleCabinet, HingeCabinet))
+        ]
+        cls.joints = [
+            cls.model.joint(name)
+            for cab in cls.cabinets
+            for name in cab.door_joint_names
+        ]
+
+    @classmethod
+    def tearDownClass(cls):
+        cls.env.close()
+
+    def _release(self, degrees):
+        """Angles (degrees) of all doors 2 s after they were let go at rest."""
+        data = mujoco.MjData(self.model)
+        data.qpos[:] = self.env.sim.data.qpos
+        # park the robot away from the doors
+        data.qpos[self.model.joint("mobilebase0_joint_mobile_forward").qposadr] -= 20
+        for joint in self.joints:
+            sign = np.sign(joint.range.sum())
+            data.qpos[joint.qposadr] = sign * np.radians(degrees)
+        mujoco.mj_step(self.model, data, int(2 / self.model.opt.timestep))
+        return [abs(np.degrees(data.qpos[j.qposadr[0]])) for j in self.joints]
+
+    def test_door_shuts_itself_when_left_ajar(self):
+        for degrees in (5, 15, 20):
+            self.assertLess(max(self._release(degrees)), 1)
+
+    def test_door_stays_when_left_open(self):
+        for degrees in (30, 60, 85):
+            np.testing.assert_allclose(self._release(degrees), degrees, atol=1)
+
+    def test_door_does_not_touch_its_cabinet(self):
+        excluded = {(s >> 16, s & 0xFFFF) for s in self.model.exclude_signature}
+        for joint in self.joints:
+            door = joint.bodyid[0]
+            pair = (self.model.body_parentid[door], door)
+            self.assertIn(tuple(sorted(pair)), excluded)
+
+    def test_door_weighs_as_much_as_a_board(self):
+        for cab in self.cabinets:
+            mass = sum(
+                self.model.body_subtreemass[self.model.joint(name).bodyid[0]]
+                for name in cab.door_joint_names
+            )
+            self.assertAlmostEqual(mass / (cab.size[0] * cab.size[2]), 12.6, delta=0.2)
+
+
+if __name__ == "__main__":
+    unittest.main()
```
`fix.diff` holds a stand-in for robosuite (`robosuite/utils/binding_utils.py`), used only to measure.

## stand_in
`fix.diff` makes the same edits as the branch in the finished XML of a kitchen, just before it is compiled.
- Compiled models: `compare_models.py` (dump on both trees, then diff) on OpenCabinet, CloseCabinet, OpenDrawer, PickPlaceCounterToCabinet and ResetCabinetDoors. Of 488 fields only file paths and `geom_rgba` differ. `geom_rgba` also differs between the uncorrected model and the stand-in: 37 rows of random collision-geom colours.
- State hashes: 18 of 18 seeds equal (`evidence/standin_hashes.md`; 11 target, 7 pretrain; the branch run with `PJL_VERSION=pjl/fixes/open_cabinet-F01/runs/version_branch.json $RUN --base none`).
- Saved models (`old_recording.py`): a model saved with the fix and loaded again gives the same hash. A model saved **before** the fix and loaded by the fixed code keeps its old doors and gives the old hash, so recorded datasets replay as before.
- They differ on one path: the stand-in acts wherever a model passes through `MjSim.from_xml_string`, so it would add the hinge a second time to a model saved with the fix, and would also change an old saved model. The branch does neither. No measurement here loads a saved model through the stand-in.

To run the branch, its export is in `sim/.exports/robocasa-39d8278856ed` (made by `mk_version.sh`: the pinned export with the branch's code).

## upstream_status
Upstream head at fix time: robocasa 8471065f52d088a0070d310c0d6ed599d099089e, the pinned commit. Issues and pull requests searched for "cabinet door" and "hinge": none about cabinet hinges.
Open pull requests that change a file of the fix (`gh pr list`, `git merge-tree`):
- open PR https://github.com/robocasa/robocasa/pull/254 | `kitchen.py` | conflicts in `kitchen.py`: both add lines right after the task is made | with both blocks kept, this fix's 4 tests pass; 254 has no tests
- open PR https://github.com/robocasa/robocasa/pull/255 | `kitchen.py` | merges cleanly | not needed: it corrects something else
- open PR https://github.com/robocasa/robocasa/pull/226 | `kitchen.py` | merges cleanly | not needed: it corrects something else
- open PR https://github.com/robocasa/robocasa/pull/206 | `kitchen.py` | merges cleanly | not needed: it corrects something else
- open PR https://github.com/robocasa/robocasa/pull/212 | `kitchen.py` | conflicts, but only in files this fix does not touch (`README.md`, `setup.py`, `eval_utils.py`) | not needed: it corrects something else

## tests
New: `tests/test_cabinet_doors.py`, 4 tests in one kitchen (shuts when left ajar, stays when left open, does not touch its cabinet, weighs as much as a board). With the fix 4 pass; on the pinned commit 3 fail and 1 passes (stays when left open).
`python3 pjl/suite.py --repo pjl/fixes/runs/robocasa --rev pjl/open_cabinet-F01 --against 8471065f52d088a0070d310c0d6ed599d099089e --py $PY`, with robosuite's export in `PYTHONPATH`: before 1 passed, 5 failed, 2 errors; after 1 passed, 5 failed, 6 errors. The 4 more are the new tests: `suite.py` checks the code out without robocasa's downloaded assets, so no kitchen can be built there. No existing test changed.
The same tests in trees that have the assets (`runs/tests.sh`, `runs/up_*.txt`): equal on both sides, 3 pass and 3 fail. `test_env_determinism` stops on both sides at an incomplete `rgba` in a kitchen's XML; the other two failures are also on both sides.
Style: black 22.10.0, the version of `.pre-commit-config.yaml`: clean.

## generality
Where it occurs: all doors of `SingleCabinet` and `HingeCabinet`. `door_survey.py` builds each of the 60 kitchen layouts and tests every such door, 1509 in all (`evidence/door_survey.txt`):
| all 1509 doors, robot idle | as is | with the fix |
|---|---|---|
| shut 4 s after release at 5 degrees | 9 | 1500 |
| shut 4 s after release at 20 degrees | 2 | 1481 |
| moved less than 1 degree in 4 s from 45 degrees | 735 | 1398 |
| median opening torque at 4 / 20 / 60 degrees, N m | 1.57 / 5.93 / 0.35 | 4.01 / 1.69 / 0.61 |
| touch their own cabinet | 1509 | 0 |

The 28 doors that do not shut from 5 or 20 degrees all touch something else: the parked robot base, or a neighbouring fixture. In this survey all doors are released together, so some also meet the robot at 45 degrees.
Seven doors overlap a neighbour by about 1 mm or more when shut (layouts 10, 27, 50, 59: floor, counter, stove hood). That is a fault of those layouts, present before and not corrected here, and the spring makes it worse in one: in layout 50 it presses two doors against the stove hood that overlaps them by 1 mm, and opening them takes 24 and 25 N m instead of 6.3 and 6.7 (`overlap_open.py`, `evidence/overlap_open.txt`). The two doors of layout 59 need 4.5 and 4.8 N m further opening torque instead of 4.0 and 3.9. The three doors of layouts 10 and 27 do not open at 60 N m on either side.

Where it does not occur:
- Rest of the kitchen: `model_diff.py` compares the compiled models of five tasks. Every changed row of mass, inertia, damping and friction belongs to a hinged door; drawers, appliances, objects and robot are value-identical. The other changes are the added springs and exclusions.
- Trajectories are not bit-identical in kitchens, because every kitchen has such doors and one solver handles all contacts. In ten robocasa tasks with random actions the largest joint speed is the same to 0.01, with no solver warnings.
- Without a cabinet (robosuite Lift): bit-identical.
- Robots: also runs with Tiago and PandaMobile. GR1 was not run (its controller needs a package that is not installed here); XArm7 and SpotWithArmFloating stop at a missing camera name.
- Drawer fronts use the same light panels. They are left as they are: the case did not examine drawers, and a drawer's weight belongs together with its runner friction.

## cost
`python3 pjl/cost.py`, command in `runs/cost.sh`. It times the robocasa branch itself, not the stand-in. The scene runs with its early end switched off (`scene_fixed_steps.py`), because `cost.py` refuses to compare episodes of different length. The bug occurs in every environment but Lift.

pass: run time +0.6 % (98 % interval -1.1 to +3.4 %, limit 5 %) over 6 environments, 132 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 4 | 6.01 | 5.98 | -0.3 % | 2267 | 2263 |
| scene pretrain | 30 | 5.40 | 5.54 | +1.7 % | 2204 | 2201 |
| CloseCabinet | 20 | 1.47 | 1.51 | +2.4 % | 2314 | 2315 |
| OpenDrawer | 4 | 1.62 | 1.65 | +1.3 % | 2507 | 2510 |
| PickPlaceCounterToCabinet | 4 | 1.50 | 1.35 | -11.7 % | 2301 | 2292 |
| Lift (no cabinet) | 4 | 0.75 | 0.75 | +1.1 % | 845 | 845 |

No environment stayed `open`. Peak memory is within 10 MB on both sides. The difference of -11.7 % in PickPlaceCounterToCabinet comes from 4 pairs and is not claimed as a gain.

What costs time is one friction row per door in the solver, 20 to 30 per kitchen, and it cannot be smaller: without it a door has no friction.

## correctness
Key measurement, pretrain seed 3 (`runs/key_as_is`, `runs/key_fixed`; `evidence/run_door.json`): as is, the right door is left at 8.0 degrees and the task succeeds. With the fix that door reaches 5.0 degrees, shuts, and the recorded motion fails.
Door alone, no robot (`door_alone_fix.py`, `evidence/door_alone.json`):
| | as is | fixed | expected |
|---|---|---|---|
| opening torque at 4 degrees, N m | 0.35 | 4.01 | 4.1 (case, from S1) |
| opening torque at 20 degrees, N m | 9.22 | 1.69 | 1.5 (case, from S1) |
| released at 5, 10, 15, 20, 22 degrees | stays | shut in 0.17 to 0.99 s | shuts below about 23 |
| released at 25, 30, 45, 70 degrees | stays | stays | stays |
| mass, kg | 0.22 | 6.38 | 6.3 |

Spring line against the measured curve: rms 0.16 N m, largest difference 0.38 N m (`fit_spring.py`, least squares: 3.42 N m, 10.30 N m/rad, 26.0 degrees).
Flip test with the real fix on all 78 seeds of the scene (`evidence/flips.md`; the 156 harmless and 78 as-is runs are kept ones from earlier roles): "10 of 78 results change (9 success to failure, 1 failure to success); a harmless change flips 4 of 156: flips". On the Investigator's 26 seeds it changes the same 5 as the demo; on the Judge's 26 it changes 3 (target 37 and 41, pretrain 24) where the demo changed 2.
Side effects: a door that swings shut reaches at most 85 degrees/s and rebounds by at most 0.8 degrees. No solver warnings. The action size and the state (`qpos`, `qvel`) keep their size; `ctrl` grows by one unused entry per door.
Starting angles: tasks open doors to 90 % or more. The exception is `ResetCabinetDoors`, which draws from 25 % (22.5 degrees) for one cabinet; a door drawn just below 23 degrees shuts itself.
New behaviour that is not real: the two doors of layout 50 above, wedged against the hood. The cause is the overlap in that layout, not the hinge; moving the hood or the cabinets there would be a separate change.
Not certain: the torque rests on one measured cabinet and a lever arm of 0.4 m that is an estimate; the damping is an estimate. All doors get the same spring, whatever their size.

## interactions
No fix was approved before. With `--base pjl/fixes/open_cabinet-F01/current.diff`, pretrain seed 3 gives the same state hash (9473b39c5162) as with `--diff fix.diff`, and the task fails.

## video
`evidence/key.mp4`: as is | fixed, pretrain seed 3, camera top, 9.6 to 18.4 s, as in the case, made with the stand-in (bit-identical to the branch):
`$VIDEO pjl/fixes/open_cabinet-F01/runs/key_as_is pjl/fixes/open_cabinet-F01/runs/key_fixed --out pjl/fixes/open_cabinet-F01/evidence/key.mp4 --cam top --t0 9.6 --t1 18.4 --labels "as is" "fixed"`

## balance
No option, flag or gate. The spring is three numbers instead of the demo's table; the flips on the Investigator's seeds are the same. One spring for all door sizes is simple, but a very tall door has more hinges in reality; no source gives a rule for the torque.
Extra code: one method that hangs a door (weight and exclusion), and six lines in `kitchen.py`, needed because robosuite's task drops the actuators and contacts of its objects. The `isinstance` check there keeps the dormant motors of other fixtures off.

## pr_text
Cabinets: realistic hinges for cabinet doors

**What is wrong**

The doors of `SingleCabinet` and `HingeCabinet` do not behave like doors on real cabinet hinges:

- The hinge has only viscous damping. A door left ajar stays ajar. Most real cabinet hinges have a spring that pulls the door shut from about 20 to 35 degrees.
- The door's back edge turns into its own cabinet, by up to 1.9 mm between 5 and 45 degrees. Opening one door takes 9.2 N m at 20 degrees; a measured real door needs about 1.5 N m there.
- A 0.55 x 0.92 m door weighs 0.2 kg. In 16 to 18 mm fibreboard it weighs about 6 kg.

**What this changes**

- Hinge friction of 0.56 N m and damping of 0.3 N m s/rad (was 0 and 2).
- A closing spring: 3.4 N m near shut, falling to 0 at 26 degrees. It is a passive `general` actuator with zero gain, because a joint's `stiffness` can only grow with the angle. It ignores `ctrl`.
- Doors weigh 12.6 kg/m^2 and no longer collide with the cabinet they hang on.
- `kitchen.py` adds the cabinets' actuators and contact exclusions to the model, since the task merges only bodies and assets.

The spring and friction are fitted to the force measured on a real cabinet door in Jain et al., "The Complex Structure of Simple Devices" (BioRob 2010), with an assumed lever arm of 0.4 m. The damping is an estimate.

**Effect**

I released all 1509 hinged doors in the 60 layouts at 5 degrees: 1500 are shut 4 s later (before: 9). The other 9 are blocked by the parked robot or by a neighbouring fixture they touch. Drawers, appliances and objects keep their exact model values.

I also replayed published `OpenCabinet` demonstrations and counted how many change result, against a harmless 5 % change of the old door parameters:

| Demonstrations | Correction | Results that change | Harmless change |
|---|---|---|---|
| 78, target and pretrain | this PR | 10 (9 success to failure, 1 failure to success) | 4 of 156 |
| first unused set, 26 | prototype | 5 (4 success to failure, 1 failure to success) | 0 of 52 |
| second unused set, 26 | prototype | 2 (2 success to failure, 0 failure to success) | 3 of 52 |
| extension of the second set, 52 | prototype | 9 (8 success to failure, 1 failure to success) | 3 of 104 |

The sets differ: the second one alone does not show an effect, its extension does. The prototype used the same friction, damping and weight with a tabulated spring; the 78 include the first two sets. Pooled with the 26 demonstrations used to settle it, the prototype changes 8 of 52 in the first set (7 success to failure, 1 failure to success; harmless 1 of 104). All 78 of the second set and its extension together give 11 (10 success to failure, 1 failure to success; harmless 6 of 156).

The simulated gripper is weaker than the real one, so I repeated the test with real grip forces and finger friction:

| Grip | Demonstrations | Results that change | Harmless change |
|---|---|---|---|
| 30 N | first set, 26 | 5 (2 success to failure, 3 failure to success) | 1 of 52 |
| 70 N | first set, 26 | 3 (2 success to failure, 1 failure to success), unclear | 1 of 52 |
| 70 N | first set and the 26 before it, 52 | 6 (3 success to failure, 3 failure to success) | 1 of 104 |
| 70 N | extension, 52 | 8 (6 success to failure, 2 failure to success) | 0 of 104 |

A replay does not react to a door that shuts, so these numbers show that recorded motions no longer fit, not that a policy would fail.

**Compatibility**

- Models saved in existing datasets keep their old doors and replay bit-identically.
- `qpos`, `qvel` and the action space keep their size. `ctrl` gets one unused entry per door.
- New rollouts will differ from existing demonstrations when a door is left ajar.
- Run time: +0.6 % over six environments (98 % interval -1.1 to +3.4 %).

**Not changed**

- Seven doors overlap a neighbour when shut (layouts 10, 27, 50 and 59). That was so before, but the spring makes it worse in layout 50: two doors there are pressed against the stove hood and take about 25 N m to open instead of 6.5. Moving that hood or its neighbours by 1 mm should be a separate change.
- Drawer fronts are as light as the doors were.

**Merging**

This conflicts with #254 in `kitchen.py`: both add lines right after the task is created. The one merged second should keep both blocks; this PR's tests pass that way.

**Tests**

`tests/test_cabinet_doors.py` has 4 tests; 3 of them fail without the change.

