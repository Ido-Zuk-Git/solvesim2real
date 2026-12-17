# Fix pickplace-F01

## case
pickplace-R01, BASE yes. Started with the accepted XML changes and audited the other standalone mesh assets.
- P1 | Enclose the cereal collision mesh in its upright placement disk.
- P2 | Enclose milk, bread and can with the same rule. The audit also found an undersized bottle disk.

## level
- Engine | Reject or resolve initial penetration in MuJoCo. The sampler accepts origins before stepping. [MuJoCo collision documentation](https://mujoco.readthedocs.io/en/stable/computation/index.html#collision-detection) describes convex mesh contacts and signed distances. Those are working as intended. Changing contact response cannot make an intersecting reset valid.
- Simulator core | Compute per-pair rotated hull tests. Possible but would require sampling yaw earlier, processing compiled geometry and changing the rejection policy for unrelated objects. The existing disk test in robosuite/utils/placement_samplers.py already suffices when its inputs bound the mesh and the vertical condition holds.
- Model defaults | Chosen. For each affected upright mesh, set the first coordinate of horizontal_radius_site to the smallest enclosing value at 0.1 mm precision. Loading the asset automatically selects this bound. The other coordinates, mesh, mass, solver, sampler flags and global defaults stay unchanged.
- Special case | Reject particular PickPlace poses. Feasible but misses reuse of these assets by other robots and downstream scenes.

## patch
Branch `pjl/pickplace-F01` in `pjl/fixes/runs/upstream`, commit 559645079e912bdc6cd3f6f3dfc613ed47f3b0b8, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c.
```diff
diff --git a/robosuite/models/assets/objects/bottle.xml b/robosuite/models/assets/objects/bottle.xml
index 5b83fb2..6e2c215 100644
--- a/robosuite/models/assets/objects/bottle.xml
+++ b/robosuite/models/assets/objects/bottle.xml
@@ -12,7 +12,7 @@
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.082" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.075" name="top_site"/>
-      <site rgba="0 0 0 0" size="0.005" pos="0.0254 0.0254 0" name="horizontal_radius_site"/>
+      <site rgba="0 0 0 0" size="0.005" pos="0.0297 0.0254 0" name="horizontal_radius_site"/>
     </body>
   </worldbody>
 </mujoco>
\ No newline at end of file
diff --git a/robosuite/models/assets/objects/bread.xml b/robosuite/models/assets/objects/bread.xml
index a5796c2..7cf053a 100644
--- a/robosuite/models/assets/objects/bread.xml
+++ b/robosuite/models/assets/objects/bread.xml
@@ -11,7 +11,7 @@
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.045" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.03" name="top_site"/>
-      <site rgba="0 0 0 0" size="0.005" pos="0.03 0.03 0" name="horizontal_radius_site"/>
+      <site rgba="0 0 0 0" size="0.005" pos="0.0313 0.03 0" name="horizontal_radius_site"/>
     </body>
   </worldbody>
 </mujoco>
\ No newline at end of file
diff --git a/robosuite/models/assets/objects/can.xml b/robosuite/models/assets/objects/can.xml
index d9c222b..b868f1c 100644
--- a/robosuite/models/assets/objects/can.xml
+++ b/robosuite/models/assets/objects/can.xml
@@ -11,7 +11,7 @@
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.06" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.04" name="top_site"/>
-      <site rgba="0 0 0 0" size="0.005" pos="0.025 0.025 0" name="horizontal_radius_site"/>
+      <site rgba="0 0 0 0" size="0.005" pos="0.0251 0.025 0" name="horizontal_radius_site"/>
     </body>
   </worldbody>
 </mujoco>
\ No newline at end of file
diff --git a/robosuite/models/assets/objects/cereal.xml b/robosuite/models/assets/objects/cereal.xml
index 708de0f..86212e9 100644
--- a/robosuite/models/assets/objects/cereal.xml
+++ b/robosuite/models/assets/objects/cereal.xml
@@ -11,7 +11,7 @@
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.10" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.03" name="top_site"/>
-      <site rgba="0 0 0 0" size="0.005" pos="0.04 0.03 0" name="horizontal_radius_site"/>
+      <site rgba="0 0 0 0" size="0.005" pos="0.0523 0.03 0" name="horizontal_radius_site"/>
     </body>
   </worldbody>
 </mujoco>
diff --git a/robosuite/models/assets/objects/milk.xml b/robosuite/models/assets/objects/milk.xml
index c6a2404..028e915 100644
--- a/robosuite/models/assets/objects/milk.xml
+++ b/robosuite/models/assets/objects/milk.xml
@@ -11,7 +11,7 @@
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.085" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.075" name="top_site"/>
-      <site rgba="0 0 0 0" size="0.005" pos="0.025 0.025 0" name="horizontal_radius_site"/>
+      <site rgba="0 0 0 0" size="0.005" pos="0.0281 0.025 0" name="horizontal_radius_site"/>
     </body>
   </worldbody>
 </mujoco>
\ No newline at end of file
diff --git a/tests/test_environments/test_placement_radius.py b/tests/test_environments/test_placement_radius.py
new file mode 100644
index 0000000..dc4727a
--- /dev/null
+++ b/tests/test_environments/test_placement_radius.py
@@ -0,0 +1,22 @@
+"""Check upright placement bounds against the compiled collision meshes."""
+
+import mujoco
+import numpy as np
+import pytest
+
+from robosuite.utils.mjcf_utils import xml_path_completion
+
+
+@pytest.mark.parametrize("name", ["bottle", "bread", "can", "cereal", "lemon", "milk"])
+def test_placement_radius(name):
+    model = mujoco.MjModel.from_xml_path(xml_path_completion(f"objects/{name}.xml"))
+    radius = model.site("horizontal_radius_site").pos[0]
+    for geom in np.flatnonzero(model.geom_group == 0):
+        mesh = model.geom_dataid[geom]
+        start = model.mesh_vertadr[mesh]
+        vertices = model.mesh_vert[start : start + model.mesh_vertnum[mesh]]
+        # Undo the compiler's mesh centering and alignment using the geom pose.
+        rotation = np.empty(9)
+        mujoco.mju_quat2Mat(rotation, model.geom_quat[geom])
+        points = vertices @ rotation.reshape(3, 3).T + model.geom_pos[geom]
+        assert np.linalg.norm(points[:, :2], axis=1).max() <= radius
```

## upstream_status
git -C pjl/fixes/runs/upstream fetch origin master and rev-parse HEAD FETCH_HEAD before editing both gave 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. No rebase. Read CONTRIBUTING.md, pyproject.toml and .pre-commit-config.yaml. The shallow history for cereal.xml ends at the pin. GitHub issues search (including PRs) in ARISE-Initiative/robosuite and google-deepmind/mujoco for "horizontal_radius", PickPlace overlap, placement sampler and mesh radius found no matching correction in the results inspected. [robosuite #835](https://github.com/ARISE-Initiative/robosuite/issues/835) concerns random sizing and seeding.

## tests
From the workspace in bash, source pjl/fixes/pickplace-F01/evidence/env.sh. Used a separate target for test and formatting dependencies. PYTEST_ADDOPTS keeps pytest flags out of the controller scripts' argument parsers.

```bash
UV_CACHE_DIR=$PWD/$r/cache pjl/capped.sh uv pip install --python $py --target $r/style black==22.10.0 isort==5.13.2
UV_CACHE_DIR=$PWD/$r/cache pjl/capped.sh uv pip install --python $py --target $r/style --no-deps h5py
PYTHONPATH=$PWD/$r/style:$PWD/$u PYTEST_ADDOPTS="$u/tests -q" pjl/capped.sh $py -m pytest
for tool in black isort; do
  PYTHONPATH=$PWD/$r/style:$PWD/$u pjl/capped.sh $py -m $tool --check $u/tests/test_environments/test_placement_radius.py
done
```
Before, 260 passed, 61 skipped, one failure. After, 266 passed, 61 skipped, the same failure (runs/before2 and runs/post). The default GR1FixedLowerBody controller requires WHOLE_BODY_MINK_IK. Following robosuite/__init__.py, bash $e/extra.sh installed Mink 0.0.5 in an isolated target and reran that single test from each export. Both passed (runs/extra). The entire suite was not rerun with Mink.

The added test passes all six assets. Running the same file separately against the pin with PYTHONPATH=$PWD/$r/style:$PWD/$u pjl/capped.sh $py -m pytest -q $r/test_placement_radius.py before applying the patch gives five failures and one pass (runs/red). Compiled maxima in mm from those assertions are bottle 29.603713, bread 31.241000, can 25.091778, cereal 52.202684 and milk 28.086705. The bottle therefore exceeds its original 25.4 mm bound even without task reuse. Black and isort pass for the added file.

## generality
Survey commands from the workspace
```bash
git -C $u grep -nE '(Bottle|Milk|Bread|Can|Cereal|Lemon)Object|get_bounding_box_(half_)?size\(' -- robosuite
git -C $u grep -nE 'horizontal_radius_site|<geom .*mesh=' -- robosuite/models/assets/objects
git -C $u grep -nE 'class PickPlace|CollisionObjectSampler|rotation_axis|ensure_valid_placement' -- robosuite/environments/manipulation/pick_place.py
```
The scope is standalone, upright, single-mesh collision assets with a radius site. The regression test measures all six, including the already conservative lemon. Nut and plate models use primitive assemblies, doors are articulated and visual targets are collision-disabled. Generated objects and robots have separate geometry. The condition is encoded at asset definition time. Only an asset whose compiled planar maximum exceeds the declared radius gets a larger radius. No new runtime condition is needed.

PickPlace and its Single, Milk, Bread, Cereal and Can subclasses use the same four-object sampler before clearing inactive objects. Even single-object seeded positions can change. The sampler shrinks its x and y ranges by the radius when boundary checks are enabled and uses the sum for pair rejection when validity checks are enabled. Both apply here. This also affects downstream boundary-only sampling. The bottle has no built-in task consumer, so distribution.py exercises it with lemon. Under arbitrary roll or pitch, custom scaling without updated sites, or a vertical guard that misses a pair, this argument gives no guarantee.

objects.py uses the same site minus bottom_offset for the bounding box half-size. Only x changes, by 4.3 mm for bottle, 1.3 for bread, 0.1 for can, 12.3 for cereal and 3.1 for milk (diff and inspection.txt). generated_objects.py uses it to offset children for corner-relative composition. No bundled composite instantiates these classes. External corner-relative assemblies using them can shift that far along local x. The site remains a conservative horizontal approximation, not an exact axis-aligned box. Custom ranges too small for the corrected disks may need widening.

## cost
```bash
bash $e/bench.sh scene 1 3
bash $e/bench.sh PickPlace 1 7 Sawyer
bash $e/bench.sh PickPlaceCan 1 7 Panda
bash $e/bench.sh Lift 1 7 Panda
for side in b f; do pjl/capped.sh $py $e/park.py $r/$side-1-552; done >$e/park.txt
bash $e/bench.sh PickPlace 8 17 Sawyer
bash $e/bench.sh Lift 8 13 Panda
python3 $e/summarize.py >$e/summary.txt
python3 $e/uncertainty.py >$e/intervals.txt
```
All individual values and trajectory hashes appear in evidence/measurements.csv, interleaved baseline (b) then fixed (f). The scene uses run.json from --no-log, all five documented seeds plus 4 through 8 to reach the configured ten, repeated three times. The spread uses fresh processes from the same exports, timed from before simulator import through close including make, reset and eight zero actions. RSS uses macOS ru_maxrss divided by 2²⁰. Both PickPlace variants invoke the changed sampler. Lift loads none of these meshes. The uncertainty check resamples whole baseline/fix pairs with replacement 10,000 times as a diagnostic for the median change. I added Sawyer and Lift repeats after the first seven to resolve timing noise and check RSS.

Medians [min, max] with relative changes, baseline then fixed, from evidence/summary.txt
```text
scene 30 matches 0
wall_s 1.3000 [1.23, 1.5] 1.3000 [1.26, 1.47] 0.0
peak_rss_mb 790.3000 [772.7, 815.8] 787.2000 [764.2, 840.4] -0.392
PickPlace-Sawyer 17 matches 0
wall_s 1.0773 [1.048, 1.2247] 1.0709 [1.0512, 1.1519] -0.594
peak_rss_mb 959.0000 [938.12, 980.5] 955.8600 [931.44, 994.75] -0.327
PickPlaceCan-Panda 7 matches 0
wall_s 1.0438 [1.0362, 1.0588] 1.0487 [1.0387, 1.0866] 0.469
peak_rss_mb 787.1900 [769.83, 791.94] 775.9200 [761.44, 791.2] -1.432
Lift-Panda 13 matches 13
wall_s 1.0493 [1.0236, 1.0782] 1.0436 [1.0276, 1.0745] -0.543
peak_rss_mb 810.0200 [794.2, 821.08] 806.8600 [794.89, 843.84] -0.39
```
All median time changes stay below the 5% ceiling. The highest upper endpoint in evidence/intervals.txt is +2.18% for wall time. No median RSS increases. These XML values add no runtime allocations or mesh processing. The rejection cost is measured end to end including reset.

Lift integration hashes match bit for bit in all 13 pairs. All three spread environments report zero warnings. Sawyer resets also go from 10.036 mm penetration to zero. In PickPlaceCan, environments/base.py clear_objects places every inactive object at (10, 10, 10) m after sampling. evidence/park.txt shows the same 39.860 mm milk/bread penetration there on both versions. No contact involves the active can. That separate parking behavior is unchanged. The can moves because it is sampled before clearing. Across the scene's ten seeds, interobject depth falls to zero throughout, including seed 3 (8.843 mm before). Maximum settled speed after correction is 0.00429 m/s rounded upward. No zero-action run succeeds at sorting.

## correctness
Run bash $e/bench.sh log. See evidence/check.txt for the case's independent convex half-space test and evidence/inspection.txt for log extrema and sampler measurements.

On seed 552, a ball of radius 4.1647 mm fits inside both cereal and can before integration. At the original 66.131 mm separation the old 65 mm guard passes. The new 77.4 mm guard rejects that same pair because the signed vertical test holds (case explanation, equations 2 and 2a). A disk containing the vertices contains their convex hull under any yaw. By the triangle inequality the two centers cannot be farther apart than the sum of their radii if a shared point exists. After resampling, every pair has negative optimum signed clearance in the common-ball test. The logged interobject depth drops from 10.036 mm to zero. The separate 0.297 mm floor penetration remains. Seed 3 also has disjoint reset hulls after the fix.

Seed 552 peak displacement falls from 179.878 to 6.030 mm, cereal final tilt from 92.19 to below 0.001 degrees, peak normal force from 14.404 to 1.232 N, peak kinetic energy from 0.04074 to 0.00342 J and mechanical energy span from 0.04414 to 0.00499 J. Maximum solver iterations fall from 14 to 10 with zero warnings throughout. The seed 3 correction likewise has zero warnings. Poses change, so this does not isolate causation for subsequent tipping or speed. These are settling checks only.

With RNG seed 0, all 10,000 calls per side completed in both samplers. PickPlace proposals rise from 49,749 to 55,890 (maximum per call 16 to 21). Cereal center standard deviations in x and y shrink from 62.33 and 90.75 mm to 55.75 and 85.27 mm. Can spread increases from 71.65 and 100.75 to 73.96 and 102.70 mm. This is the expected tradeoff of reserving space before choosing yaw, including excluding some safe orientations. In the separate bottle and lemon sampler proposals rise from 29,150 to 32,659 and bottle x spread falls from 43.10 to 40.47 mm.

## interactions
No earlier approved fixes. The log command above also runs seed 552 with --base $f/current.diff. It gives zero interobject depth and the same six disjoint hull pairs and 6.030 mm peak displacement. cmp $f/fix.diff $f/current.diff confirms identical patches.

## video
```bash
python3 sim/tools/video.py $c/runs/as_is $r/fixed --out $e/key.mp4 --cam side --t0 0 --t1 0.4 --slow 6 --labels "as is" "fixed"
```
The right side uses the committed change exported by the log command.

## balance
Five data corrections and a regression test. No new knobs, flags or runtime code. At the chosen 0.1 mm granularity each previous increment falls below the measured maximum, including the 25.092 mm can and the 29.604 mm bottle. A tighter yaw-dependent test could recover some rejected placements but would change the sampler algorithm and RNG sequence for unrelated objects too.

## pr_text
Bound upright mesh objects with their placement radii

PickPlace can accept an intersecting can and cereal box at reset. With Panda and seed 552, their centers are 66.13 mm apart. The sampler requires only 65 mm because the radius sites understate the collision meshes. The pair starts with about 10 mm of penetration.

- Set the placement radii of cereal, can, milk, bread and bottle to the maximum horizontal collision vertex distance rounded up to 0.1 mm. Bottle has the same error even though PickPlace does not use it.
- Add a parameterized regression test that accounts for mesh scaling and compiler alignment. Include lemon as an unchanged control.
- Keep collision shapes and the sampling algorithm unchanged.

This changes seeded poses, rejection rates and the x half-size returned for those objects. Custom corner-relative composites or tight sampling ranges may need adjustment. The disk bound assumes upright objects rotated about z.

Reproduction with robosuite and MuJoCo 3.9.0

```python
import robosuite

env = robosuite.make("PickPlace", robots="Panda", seed=552, has_renderer=False,
                     has_offscreen_renderer=False, use_camera_obs=False)
env.reset()
model, data = env.sim.model._model, env.sim.data._data
ids = {env.obj_body_id[obj.name] for obj in env.objects}
print(min([0.0] + [c.dist for c in data.contact if set(model.geom_bodyid[c.geom]) <= ids]))
env.close()
```

The minimum drops in magnitude from about −0.01004 m to zero. All ten sampled Panda seeds start free of interobject penetration after the change. The median elapsed time for make, reset and a short settling run was 1.30 s on both versions.

Black and isort pass for the new test. With the same dependencies, pytest reported 260 passing before and 266 after, with 61 skipped and one GR1FixedLowerBody failure on each run. That test passed on both versions when rerun separately with the optional Mink controller installed.
