# Fix open_fridge-F01

## case
open_fridge-R01, kept parts:
- P1 no door seal: a closed refrigerator door is held by 1 N m of hinge friction only.
- P2 door solids at the default density of water.

BASE yes. `demo.diff` was the starting point. Kept from it: door mass from the area of the front, a passive actuator per door as the seal, both set in `fridge.py`. Changed, because ruling.md says that one seal strength and one food load are not general:
- **Mass: empty door (15.2 kg/m2), not fully loaded (36.06).** The modelled door bins are empty, and how much food a household keeps there is not a property of the model. Both values come from the case's source S2.
- **Seal: one pressure on the front of the door (65 Pa), not 25 N on every door.** Pull-off force = pressure x area, so a larger door is held harder: 14.0 to 37.1 N at the handle over the 83 hinged doors, median 25.0. (The first version of this fix used 12 N per metre of gasket; changed after the review, see review_answers.)
- **Pull-out freezer fronts are covered**; the demo covered hinged doors only.

The mass and the range were fixed before the first corrected run of this fix (`evidence/sizes_frozen.md`). The pressure law was chosen after the review, from the sources and the door sizes only, and fixed before any run with it (`evidence/sizes_frozen_return.md`).

## level
Cause: RoboCasa's refrigerator models state no door mass and no closing force. The engine then does what it documents.
- engine | give MuJoCo another default density, or a gasket element | not acceptable. 1000 kg/m3 is documented (XML reference, body/geom density: "The internal default of 1000 is the density of water in SI units", case source S5), so it is not an engine bug. Closing forces that fade can already be written with its actuators.
- simulator core (robosuite) | merge the actuators of objects in `Task.merge_objects` | not acceptable. All 50 refrigerator files already declare a motor of gear 50 on every joint, which robosuite leaves out today. Merging them would add motors to every appliance (`<actuator>` in the model files, `robosuite/models/tasks/task.py`, `merge_objects`).
- model defaults, asset files | write density and seal into the 50 `model.xml` | right place in principle, but the files are in no repository, they come with the asset download. A seal written there would also be dropped by `merge_objects`.
- **model defaults, RoboCasa's `Fridge` class | chosen** | the one place every refrigerator passes through, whatever its model, size, layout or task. `Kitchen` adds the seals, because it builds the task model.
- special case | set the values in the task `OpenFridge` | rejected: 21 other tasks named after the fridge or freezer, and every kitchen, use the same doors.

No engine build was needed or tried.

## patch
Branch `pjl/open_fridge-F01` in `pjl/fixes/runs/upstream` (a clone of **RoboCasa**, not robosuite: SCENE.md (not included), notes for the later roles), commit 7231920758a6d4815a2f955fdcefc54960f0b4da, based on RoboCasa's pinned commit 8471065f52d088a0070d310c0d6ed599d099089e. `fix.diff` and `current.diff` hold the change under `robocasa/`; the new test is only on the branch, because the scene's tree has no RoboCasa tests.
```diff
diff --git a/robocasa/environments/kitchen/kitchen.py b/robocasa/environments/kitchen/kitchen.py
index f7f5093..987da44 100644
--- a/robocasa/environments/kitchen/kitchen.py
+++ b/robocasa/environments/kitchen/kitchen.py
@@ -639,6 +639,10 @@ class Kitchen(ManipulationEnv, metaclass=KitchenEnvMeta):
             enable_multiccd=True,
             enable_sleeping_islands=False,
         )
+        # the task merges the bodies and assets of fixtures, but not their actuators
+        for fxtr in self.fixtures.values():
+            if isinstance(fxtr, Fridge):
+                self.model.actuator.extend(fxtr.door_seals)
 
     def _load_model(self, attempt_num=1):
         """
diff --git a/robocasa/models/fixtures/fridge.py b/robocasa/models/fixtures/fridge.py
index ba86b8b..2e7fc3f 100644
--- a/robocasa/models/fixtures/fridge.py
+++ b/robocasa/models/fixtures/fridge.py
@@ -1,9 +1,21 @@
+import xml.etree.ElementTree as ET
+
 import numpy as np
 from robocasa.models.fixtures import Fixture
 import robosuite.utils.transform_utils as T
 from robocasa.utils.object_utils import obj_inside_of, get_fixture_to_point_rel_offset
 from robosuite.utils.mjcf_utils import string_to_array as s2a
 
+# Mass of an empty refrigerator door per area of its front [kg/m^2]: 13.45 kg for 1.276 x 0.695 m
+# (Kapadia et al., IJRTE 8(2), 2019)
+DOOR_MASS_PER_AREA = 15.2
+# Pressure that holds a closed door shut [Pa]: suction of the cold interior and magnetic gasket together. With it the
+# median door in the assets needs 25 N at the handle to open, the median of 13 household appliances (Jain et al.,
+# BioRob 2010, Fig. 7). Doors differ: two doors of one new refrigerator need about 150 Pa (Kapadia et al., Tables 3, 4)
+SEAL_PRESSURE = 65.0
+# Opening at which the seal's pull has faded to zero [m]: about 4 degrees for a 0.7 m wide door (Jain et al., Fig. 1)
+SEAL_RANGE = 0.05
+
 
 class Fridge(Fixture):
     """
@@ -16,6 +28,8 @@ class Fridge(Fixture):
         super().__init__(
             xml=xml, name=name, duplicate_collision_geoms=False, *args, **kwargs
         )
+        self._set_door_physics()
+
         self._fridge_door_joint_names = []
         self._freezer_door_joint_names = []
         self._drawer_joint_names = []
@@ -36,6 +50,58 @@ class Fridge(Fixture):
             reg_name for reg_name in self._regions.keys() if "freezer" in reg_name
         ]
 
+    def _set_door_physics(self):
+        """
+        Gives each outer door (hinged door or pull-out freezer front) the mass of a real one of its size, and
+        creates the actuator that acts as its seal. The actuators are collected in self.door_seals, the
+        environment adds them to the model.
+        """
+        self.door_seals = []
+        for body in self._obj.findall("body"):
+            joint = body.find("joint")
+            if joint is None or not joint.get("name").endswith("door_joint"):
+                continue
+
+            geoms = [g for g in body.iter("geom") if g.get("group") == "0"]
+            volume, low, high = 0, np.inf, -np.inf
+            for geom in geoms:
+                pos, size = s2a(geom.get("pos")), s2a(geom.get("size"))
+                if geom.get("type") == "cylinder":
+                    volume += 2 * np.pi * size[0] ** 2 * size[1]
+                    size = size[[0, 0, 1]]
+                else:
+                    volume += 8 * np.prod(size)
+                quat = T.convert_quat(s2a(geom.get("quat", "1 0 0 0")), to="xyzw")
+                extent = np.abs(T.quat2mat(quat)) @ size
+                low, high = np.minimum(low, pos - extent), np.maximum(
+                    high, pos + extent
+                )
+            width, _, height = high - low
+
+            area = width * height
+            density = DOOR_MASS_PER_AREA * area / volume
+            for geom in geoms:
+                geom.set("density", str(density))
+
+            if joint.get("type") == "hinge":
+                # torque about the hinge
+                pull = SEAL_PRESSURE * area * width / 2
+                fade = SEAL_RANGE / width
+            else:
+                pull = SEAL_PRESSURE * area
+                fade = SEAL_RANGE
+            self.door_seals.append(
+                ET.Element(
+                    "general",
+                    name=joint.get("name") + "_seal",
+                    joint=joint.get("name"),
+                    gainprm="0",
+                    biastype="affine",
+                    biasprm=f"{-pull} {pull / fade} 0",
+                    forcerange=f"{-pull} 0",
+                )
+            )
+
     def get_reset_regions(
         self,
         env,
diff --git a/tests/test_fridge_doors.py b/tests/test_fridge_doors.py
new file mode 100644
index 0000000..04cb158
--- /dev/null
+++ b/tests/test_fridge_doors.py
@@ -0,0 +1,48 @@
+import os
+import unittest
+
+import mujoco
+import numpy as np
+
+import robocasa
+from robocasa.models.fixtures import Fridge
+
+FRIDGE_DIR = os.path.join(robocasa.models.assets_root, "fixtures/fridges")
+
+
+class TestFridgeDoors(unittest.TestCase):
+    def test_door_mass_and_seal(self):
+        """
+        Every outer door has a plausible mass, needs a plausible pull to open, and moves freely once open.
+        """
+        for model_name in sorted(os.listdir(FRIDGE_DIR)):
+            fridge = Fridge(xml=f"fixtures/fridges/{model_name}", name="fridge")
+            # as in the environment: seals added, only collision geoms have mass
+            for motor in list(fridge.actuator):
+                fridge.actuator.remove(motor)
+            fridge.actuator.extend(fridge.door_seals)
+            fridge.root.find("compiler").set("inertiagrouprange", "0 0")
+            model = mujoco.MjModel.from_xml_string(fridge.get_xml())
+            data = mujoco.MjData(model)
+
+            self.assertGreater(model.nu, 0)
+            for i in range(model.nu):
+                joint = model.joint(model.actuator_trnid[i, 0])
+                with self.subTest(model=model_name, joint=joint.name):
+                    mass = model.body_subtreemass[joint.bodyid[0]]
+                    self.assertTrue(2 < mass < 20, mass)
+
+                    is_hinge = joint.type[0] == mujoco.mjtJoint.mjJNT_HINGE
+                    seal = []
+                    for qpos in [0.0, 0.3]:
+                        data.qpos[:] = 0
+                        data.qpos[joint.qposadr[0]] = qpos
+                        mujoco.mj_forward(model, data)
+                        seal.append(data.qfrc_actuator[joint.dofadr[0]])
+                    low, high = (3, 30) if is_hinge else (10, 45)
+                    self.assertTrue(low < -seal[0] < high, seal[0])
+                    self.assertEqual(seal[1], 0)
+
+
+if __name__ == "__main__":
+    unittest.main()
```

## upstream_status
`$UPSTREAM` on 2026-12-28: both heads are the pinned commits (RoboCasa 8471065f52d0, robosuite 5ce6643f3092), nothing moved.
Issues and pull requests of robocasa/robocasa, GitHub search API: "gasket" 0, "density" 0, "fridge" 3 (244, 136, 76: none on door physics), "door" in titles 1 (126, single-door cabinets), "frictionloss" 1: [pull request 250](https://github.com/robocasa/robocasa/pull/250), open, which sets the sink handle's joint values in the fixture class in the same way. No duplicate found. The same search in robosuite and MuJoCo was refused (rate limit); the Scout and the Judge had searched robosuite.

## tests
`bash pjl/fixes/open_fridge-F01/scripts/suite.sh <pinned export>` (the `suite.py` command, with robosuite on the path): before 2 passed, 1 failed; after 3 passed, 1 failed. Only change: `tests/test_fridge_doors.py::TestFridgeDoors::test_door_mass_and_seal: absent -> passed` (new test, all 50 models).
- To load kitchens at all, the downloaded assets were linked into the suite's two checkouts under `pjl/cache/trees/` (`scripts/link_assets.py`).
- Failing on both sides: `test_env_determinism`. It mocks `numpy.random.uniform`, so no kitchen loads ("attribute 'rgba' does not have enough data"). Its comparison without the mocks (`scripts/determinism_subset.py`), on the 22 tasks named after the fridge or freezer: 21 pass with the fix, `FreezeIceTray` fails. It failed without the fix too (first version's run, by the same 1.36558822 m); the cause is upstream's random start, see generality.
- Left out: `test_dataset_playback.py` (needs the data sets, writes outside the workspace), `test_tasks_validity.py` and `test_novel_instruction.py` (render hundreds of tasks to the author's home directory). In their place: 14 tasks built and stepped, see generality.
- Style: black 22.10.0 leaves the three files unchanged.

## generality
**Where it occurs.** `scripts/survey.py` compiles all 50 refrigerator models as RoboCasa builds them (`evidence/survey.md`):

| joints | n | mass kg as is | mass kg fixed | pull to open N as is | fixed | seal gone at |
|---|---|---|---|---|---|---|
| hinged doors | 83 | 10.4 / 33.3 / 129.1 | 4.5 / 9.6 / 14.7 | 1.3 / 2.7 / 3.9 | 14.0 / 25.0 / 37.1 | last sample zero: True |
| pull-out freezer fronts | 48 | 17.0 / 45.4 / 115.1 | 2.5 / 5.6 / 9.7 | 1.0 / 1.0 / 1.0 | 11.9 / 24.8 / 42.6 | last sample zero: True |
| inner drawers | 97 | 2.5 / 8.4 / 34.4 | 0.6 / 8.4 / 34.4 | 1.0 / 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | last sample zero: True |

min / median / max. Inner drawers changed by the fix: ('Refrigerator086', 'freezer1_door_joint')

All 83 hinged doors and 48 pull-out freezer fronts are covered. Refrigerator086's `freezer1_door_joint` is a drawer inside another drawer, with no front of its own: no seal, and its mass counts as part of the outer one.

**Condition.** A body directly under the refrigerator whose joint name ends in `door_joint`. This is the naming that RoboCasa's own `Fridge` class relies on. It is not a user setting.

**Where it does not occur.** Every kitchen layout has a refrigerator, so no kitchen is bit-identical. Instead (`scripts/env_lane.sh`, `scripts/env_compare.py`, `evidence/other_tasks.md`), 14 tasks with 100 random control steps each:
- no model value of any body outside the refrigerator changes, only the seals are added;
- no solver warnings, before or after;
- in the five tasks away from the refrigerator (cabinet, drawer, microwave, sink, stove) no other joint moves more than 0.002 (rad or m) differently. Where the robot stands at the refrigerator, differences reach 0.09, as they should when it touches a door.

Upstream's start is not fully repeatable: with the same seed, `FreezeIceTray` and `PickPlaceCounterToSink` start in one of two placements, more than 1 m apart, with and without the fix (six builds each, `scripts/start_repeat.py`, `evidence/start_repeat.txt`). Both landed on the other placement in the first run of this comparison; the table uses a repeat with the same start as the as-is run. The OpenFridge episodes are not affected: they load a recorded start (SCENE.md (not included), bit-identical).

robosuite's own tasks do not load this code.

**Not covered, same default density.** Stated here and in the PR text, not changed, because the case has no measured values for them:
- drawers inside the refrigerator: 2.5 to 34.4 kg, median 8.4;
- doors of ovens (median 3.9 kg), dishwashers (11.6), toaster ovens (1.1) and stoves (14.0) (`scripts/survey_others.py`). They have latches or springs, not magnetic gaskets.

**What rests on an assumption.**
- **Level, 65 Pa.** Fitted, not published: the median hinged door then needs 25 N at the handle, the median of S1's 13 household appliances (about 15 to 35 N). S2, the source of the door mass, measured more on one new refrigerator before its endurance test (Tables 3 and 4): 15.8 and 14.8 lb (70 and 66 N) on the 1.276 x 0.695 m door, 6.0 and 5.6 lb (27 and 25 N) on the 0.508 x 0.695 m one. That is 141 to 158 Pa, 2.3 times the value used, which gives 28.8 and 11.5 N at the edge of those doors. S1 is kept for the level because it covers 13 appliances in use, S2 one maker's new product. The stronger seal is tested under correctness.
- **Law, by area.** S1 (Sec. IV-D, caption of Fig. 1) names the cause as "the suction from the low pressure inside the refrigerator", which acts on the area. S2's two doors fit one pressure within 12 % but not one force per metre of gasket (21 to 36 N/m). Two doors of one product are thin support. The magnetic gasket adds a part that goes with the length; no source separates the two, so 65 Pa stands for both together. A law by length with the same median (12 N/m, the first version) gave 19 to 33 N instead of 14 to 37 N. Commands: `scripts/seal_law.py`, `evidence/seal_law.txt`; the 21 to 36 N/m: `runs/review/scripts/gasket_source.py`.
- S1 measured doors, not pull-out drawers. The 11.9 to 42.6 N for freezer fronts is the same pressure on the whole front: calculated, not measured.
- The suction in a real refrigerator changes with time (temperature, time since the last opening). One constant stands for all of it.
- For the freezer fronts the mass is that of a door of the same front; the basket is not added, so it is on the light side.

## cost
`bash pjl/fixes/open_fridge-F01/scripts/cost.sh <fixdir> <casedir> <as-is export> <fixed export> <out>` (the `cost.py` command), run last and alone; `evidence/cost.md`:

pass: run time +2.3 % (98 % interval -2.4 to +4.7 %, limit 5 %) over 6 environments, 264 runs; open: scene, french

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 42 | 19.71 | 21.34 | +8.3 % | 2122 | 2122 |
| french | 42 | 28.45 | 29.27 | +3.1 % | 2232 | 2232 |
| CloseFridge | 12 | 12.95 | 13.86 | +2.3 % | 2076 | 2076 |
| FreezeIceTray | 12 | 10.98 | 9.75 | -6.3 % | 2041 | 2040 |
| OpenCabinet | 12 | 11.93 | 12.28 | +0.4 % | 2177 | 2176 |
| PickPlaceCounterToSink | 12 | 12.46 | 12.23 | -2.7 % | 1979 | 1979 |

**Open: the scene and french.** Their own medians are +8.3 % (98 % interval +2.8 to +14.5 %) and +3.1 % (-0.2 to +5.7 %) after 42 pairs, the tool's limit. The reason is longer episodes: the scene's controller waits up to 3 s when a door lags, and with the fix it does so in 4 of the 10 single-door seeds (0, 2, 3, 7) and 3 of the 10 French-door seeds (0, 3, 9) that the tool uses, where it hardly did before. The same runs, split (`scripts/cost_per_second.py`, no new runs; `evidence/cost_per_second.md`):

| environment | pairs | wall time | simulated length | wall time per simulated second (98 % interval of the median) |
|---|---|---|---|---|
| scene | 42 | +8.3 % | +10.3 % (mean; 17 pairs longer) | -1.8 % (-5.4 % to +2.5 %) |
| french | 42 | +3.1 % | +4.3 % (mean; 13 pairs longer) | -1.0 % (-3.1 % to +1.6 %) |

So a simulated second is not measurably slower. The lower medians are not claimed as a gain: a waiting robot may be cheaper to simulate than a moving one.
Bug present: every environment has a refrigerator. Its doors are used in the scene, french, CloseFridge and FreezeIceTray, and only stand there in OpenCabinet and PickPlaceCounterToSink.
Peak memory: equal within 1 MB. The fix adds one actuator per door, two or more per kitchen; there is no smaller setting to choose.

## correctness
**Key measurement** (`$RUN --base <casedir>/base.diff --diff fix.diff`; `evidence/pull_fixed.csv`, `pull_fixed_s0.csv`, `doors_fixed.jsonl`):

| | as is | fixed |
|---|---|---|
| seed 2, pull needed to open | 2.4 N | 25.5 N |
| seed 2, result | door opens | robot reaches 21.3 N (50 ms mean), fingers slip off at 3.10 s, door stays shut |
| seed 0, door mass, inertia | 104.2 kg, 16.9 kg m2 | 10.6 kg, 1.73 kg m2 |
| seed 0, released at 1.08 rad | coasts past the goal | stops at 1.180 rad (75 %), untouched |

**Results of all 80 episodes** (`flip.py`, the case's harmless changes; `evidence/flips_single.md`, `flips_french.md`):
- single door: 13 of 50 results change (13 success to failure, 0 failure to success); a harmless change flips 0 of 100: flips
- French doors: 6 of 30 results change (6 success to failure, 0 failure to success); a harmless change flips 1 of 60: flips

Together 19 of 80. The first version of the fix (12 N per metre of gasket) changed 21; the two that no longer change are single door 43 and French 6.

This is **not** an independent confirmation: these seeds had been used in the case. The independent test is the Judge's, made with the demo's fully loaded door: 3 of 26 against 0 of 52, the smallest count that passes, one of the three a contact accident; the first test before it gave 0 of 17.

**The count depends on the seal's strength** (`evidence/seal_strength.md`; strength and seeds fixed beforehand, `evidence/sizes_frozen_return.md`; diff `evidence/strong_seal.diff`). The same 80 episodes with the seal at the level of S2, 150 Pa and at most 66.7 N at the latch edge (S3), 2.3 times the fix's:

| | as is | fix, 65 Pa | strong seal, 150 Pa |
|---|---|---|---|
| pull at the handle, 83 hinged doors, before the 66.7 N limit | 1.3 to 3.9 N | 14 to 37 N, median 25 | 28 to 84 N, median 54 (3 doors limited) |
| results that change, of 80 | | 19 (19 to failure) | 34 (33 to failure, 1 to success) |
| episodes that succeed, of 80 | 52 | 33 | 20 |
| door never more than 5 % open | 22 | 29 | 49 |

All 19 also change with the strong seal. The strength is therefore the least certain and a decisive number of this fix: within the range that the two sources support, the count goes from 19 to 34. With the strong seal most failures are doors that this controller does not get open at all.

**The count depends on the load.** On the 19 episodes that change, the demo's loaded door changes 8. An empty door coasts less after the recorded hand lets go, and 12 of the 19 stop at 67 to 89 % of the range.

**Which part does it** (`evidence/parts.md`, `scripts/return_parts.sh`): the mass alone changes 18 of the 19; the last one (single door 48) needs both parts. The seal alone changes 3 (single door 2 and 24, French 10), which the mass alone changes too. So at 65 Pa the seal matters less than the mass; with 150 Pa instead of 65, 15 further episodes change.

**Physics of the change**
- Seal torque about the hinge: pressure x area x half the width = 65 x width^2 x height / 2, 3.2 to 26.2 N m. On a pull-out front: 65 x area.
- It fades linearly and is zero from 5 cm of opening at the moving edge. It only ever pulls shut and gives back no more energy than was put in.
- Every one of the 131 doors, on its own: a steady pull opens it at 1.000 to 1.011 times seal plus friction, and it closes again from a slight opening (`scripts/door_dynamics.py`, `evidence/door_dynamics.json`).
- After release the pull is hinge friction and damping only, as before, 1.4 N m at 0.4 rad/s: about 2 N at the handle, the 2 to 4 N of S1's Fig. 1.

**New behaviour, and why it is real**
- Doors pushed almost shut now latch. From 0.15 rad at 1 rad/s all 83 hinged doors end shut (as is 55). At 0.3 rad/s about as many as before do (13 against 16), and the others stop a little further open, because they are lighter (`scripts/slam.py`, `evidence/slam_*.json`).
- The closed door is pressed into its joint stop: deepest 0.0107 rad in a slam (as is 0.007).

**Recorded episodes.** A kitchen restored from its saved XML keeps its old doors: 13 actuators, no seal (`scripts/restore_xml.py`, `evidence/restore_xml.txt`; one kitchen, no full recording replayed). The masses in that output (260 and 553 kg) are higher than the built 104 and 103 kg with the old code too: the saved XML does not carry the setting that leaves visual meshes out of the mass. That is separate from this fix and not changed here.

## interactions
No earlier approved fix. With `--base current.diff` alone, seeds 2 and 0 give the same state hashes as with base plus fix (3d267b764280..., 4bdf5f674133...).

## video
`evidence/key.mp4` (0.18 MB): seed 2, as is | fixed, camera, window and speed of the case's key.mp4, made with this fix. Poster `evidence/key_poster.png`.
Rendered again after the change of the seal. `bash pjl/fixes/open_fridge-F01/scripts/stage2.sh pjl/fixes/open_fridge-F01 pjl/cases/open_fridge-R01` makes the logged runs, the measurements and the video.

## balance
Three constants, one method, four lines in `Kitchen`. The pressure law is simpler than the gasket length it replaces. No option, flag or per-model table.
- Hinged and pull-out doors need separate lines, because one constant acts as a torque and the other as a force. Without them 48 freezer fronts stay as they are.
- Volume and extent are computed for boxes and cylinders, the only two shapes in the 50 files; 576 of the 2762 solids are rotated, so the rotation is needed.
- Given up for simplicity: food in the door, differences between makers, a separate magnetic part of the seal, suction that varies with time, and a curved fade. Given up for scope: inner drawers and other appliances.
- Both parts are kept: without the seal one result stays as it is (single door 48) and a closed door still opens at a few newtons, about a tenth of the measured pull. At 65 Pa most of the effect on results comes from the mass.

## pr_text
Fridge: door seal and realistic door mass

**Problem.** Nothing holds a closed fridge door shut, and the doors are very heavy.

- The only resistance is 1 N m of hinge friction, so 1.3 to 3.9 N at the handle opens a door. Thirteen household appliances (refrigerators, freezers and one microwave) needed about 15 to 35 N, median 25 N ([Jain et al., BioRob 2010](https://sites-gatech-edu.wpmucdn.com/231/files/2016/05/biorob10_everyday_mechanics.pdf?bid=231), Fig. 7).
- 49 of the 50 fridge models give no density for the collision geoms and the last one writes 1000, so the doors are solid water: 10 to 129 kg. A real 1.28 x 0.70 m door weighs [13.45 kg empty](https://www.ijrte.org/wp-content/uploads/papers/v8i2/B3034078219.pdf) (Kapadia et al. 2019).

A weak pull therefore opens the door, and after the hand lets go it coasts on where a real door would stop.

**Change.** `Fridge` sets both when it loads a model, for hinged doors and pull-out freezer fronts. `Kitchen` adds the seals to the model, as passive actuators. The model files come with the asset download, so they cannot be changed in this repository.

| | before | after | basis |
|---|---|---|---|
| mass, hinged doors | 10 to 129 kg | 4.5 to 14.7 kg | 15.2 kg per m² of front, the empty door above |
| pull to open at the handle, hinged doors | 1.3 to 3.9 N | 14 to 37 N, median 25 N | 65 Pa on the front of the door, set to match the median above |
| range of the seal | none | fades to zero over 5 cm | Jain et al., Fig. 1 |

**How strong should the seal be?** This is the least certain number here, and it matters.

- The seal stands for the suction of the cold interior and the magnetic gasket together. Jain et al. name the suction as the cause, so the force scales with the area of the door.
- The level is fitted to the median of their 13 appliances. Kapadia et al. measured more on the two doors of one new refrigerator: 66 to 70 N and 25 to 27 N, about 150 Pa. The value here gives 29 and 12 N for those doors.
- With 150 Pa (at most 66.7 N at the door's edge, the US limit for opening from inside), 34 of the 80 episodes below change instead of 19, and in 49 the door hardly opens at all (22 before this PR, 29 with it).

If you prefer the higher level, or want to randomize, `SEAL_PRESSURE` is the number to change.

**Effect** (MuJoCo 3.3.1, PandaOmron, `OpenFridge` with a controller that follows your published human demonstrations)

- With the values in this PR, 19 of 80 episodes change, all from success to failure. Changing door density and hinge friction by 5 % instead changes 1 of 160.
- Most of it comes from the mass: alone it changes 18 of the 19, the seal alone 3.
- The number also depends on how full the door is. With a fully loaded door (36 kg/m²) and a 25 N seal, 8 of the 19 change.
- These 80 episodes were also used while finding the problem, so they are not an independent test. The independent evidence is narrow: on 26 episodes not used before, with an earlier version of this change (loaded door, 25 N seal), 3 changed (0 of 52 for the 5 % change). That is the smallest count our test accepts, and one of the three was a contact accident, where the retreating hand dragged the door shut. An earlier test on 17 episodes changed none.
- In 14 other tasks nothing outside the fridge changes in the model, and there are no solver warnings.
- Run time: +2.3 % over six environments (98 % interval -2.4 to +4.7 %). `OpenFridge` episodes with this controller take longer (+8.3 % single door, +3.1 % French doors), because it waits for a door that lags; the time per simulated second does not increase measurably (-5.4 to +2.5 % and -3.1 to +1.6 %).

**Please note**

- Results on tasks that open or close the fridge will change. Following the recorded demonstrations, the hand often lets go early and relies on the heavy door coasting on, so policies trained on them may leave the door partly open.
- A kitchen restored from its saved XML keeps the old doors (checked on one kitchen; I did not replay a full recording).
- For the pull-out freezer fronts the result (12 to 43 N) is calculated from their area, not measured.
- One seal pressure and empty doors stand for all fridges. Real ones differ, and the suction also changes with temperature and time since the last opening.
- The drawers inside the fridge and the doors of ovens, dishwashers and stoves also have the default density. This PR does not change them.
- `tests/test_fridge_doors.py` checks mass and seal for all 50 models. `test_env_determinism` already fails on `main` (its mock of `numpy.random.uniform` breaks model loading); this PR does not touch it.


## review_answers
1 | Reported S2's opening forces (70, 66, 27 and 25 N; 141 to 158 Pa) in `fix.md`, `pr_text` and the code comment; removed "no published value". The level stays at the median of S1's 13 household appliances, because S2 is one maker's new product; the 2.3 times higher value and what it changes are stated. | generality ("Level, 65 Pa"), `pr_text` ("How strong should the seal be?"), `evidence/seal_law.txt`, `robocasa/models/fixtures/fridge.py`
2 | Changed the law from gasket length to area: `SEAL_PRESSURE = 65` Pa. Comments and texts call it the seal, suction and gasket together. Redone: branch, `fix.diff`, `current.diff`, survey, door dynamics, slam, all 80 episodes, parts, 14 other tasks, determinism, restored XML, suite, key measurement, interactions, video, cost. | `fix.diff`, generality ("Law, by area"), `evidence/sizes_frozen_return.md`, `evidence/survey.md`, `evidence/seal_law.txt`
3 | Ran the same 80 episodes with 150 Pa, at most 66.7 N at the edge, strength and seeds fixed beforehand: 34 results change (33 to failure, 1 to success), against 19 with the fix's 65 Pa (21 with the first version). In `pr_text`. | `evidence/seal_strength.md`, `evidence/strong_seal.diff`, `scripts/return_flips.sh`, correctness, `pr_text`
