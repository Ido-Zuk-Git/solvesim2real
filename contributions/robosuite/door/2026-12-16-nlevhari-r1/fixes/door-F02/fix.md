# Fix door-F02

## case
door-R02, robosuite 1.5.2 on MuJoCo 3.9.0. ACCEPT, BASE yes. The first branch commit 56f0054f used the demo inertials. Testing led to changes in the mass distributions. This revision addresses both return points on 2be9757c.

- P1 | Fit the rotating handle assembly inside its modeled solids at the given mass.
- P2 | Keep the panel mass inside the slab, including under built-in dynamics variation.
- P3 | Supply the same corrected inertias to the engine's air model.

The stationary frame stays unchanged. The unlocked variant was outside the episode. Its repeated error is covered for generality.

## level
The XML assets assign explicit mass properties from a differently sized assembly. The door loader chooses one file and can override hinge friction and damping. It does not recompute the tensors. The engine uses them in joint dynamics and air resistance.

- engine | Inferring all body inertias from geometry would discard intentional loads. [MJCF inertial](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-inertial) documents explicit central moments and diagonalization. [MuJoCo fluid model](https://mujoco.readthedocs.io/en/3.9.0/computation/fluid.html#inertia-model) and [passive source, lines 770–798 and 966–1016](https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/src/engine/engine_passive.c) describe the equivalent box. The engine behaves as designed.
- simulator core | Clamping moments at load or clipping random samples could leave the mass outside the body and change the randomizer for other objects. Inferring from all geoms would count overlaps. Neither the engine nor the randomizer needs changing to fit these parts.
- model defaults | Chosen. Replace the four inertial elements in the two affected assets. The internal layout determines the centers and all six components. Keep both given masses, panel center, contact surfaces, joints, air and timestep.
- special case | A controller or task override would miss direct object users. No action, seed, object name or robot checks are needed.

## patch
Branch `pjl/door-F02` in `pjl/fixes/runs/upstream`, commit 06a423b31c6c8eee28e68fa69afc0ea2fd9980fb, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c.

```diff
diff --git a/robosuite/models/assets/objects/door.xml b/robosuite/models/assets/objects/door.xml
index 5ef1c5a6..482c5483 100644
--- a/robosuite/models/assets/objects/door.xml
+++ b/robosuite/models/assets/objects/door.xml
@@ -19,11 +19,15 @@
               <geom size="0.03 0.3" pos="0.555 0 0" type="cylinder" rgba="1 1 1 1" group="1" name="r_frame"/>
               <geom size="0.03 0.3" pos="0.045 0 0" type="cylinder" rgba="1 1 1 1" group="1" name="l_frame"/>
               <body name="door" pos="0.3 0 0">
-                  <inertial pos="0.0296816 -0.00152345 0" quat="0.701072 0 0 0.713091" mass="2.43455" diaginertia="0.0913751 0.0521615 0.043714" />
+                  <!-- Two equal plates (half-sizes 110, 4.5, 115 mm), centered 13.5 mm either side
+                       of the COM along y. Leave room for independent 2% inertia perturbations. -->
+                  <inertial pos="0.0296816 -0.00152345 0" mass="2.43455" fullinertia="0.011192437866666669 0.020551659583333336 0.01027948161666667 0 0 0" />
                   <joint name="hinge" pos="0.255 0 0" axis="0 0 1" range="0.0 0.4" damping="1" frictionloss="1" limited="true"/>
                   <geom size="0.22 0.02 .29" type="box" friction="1 1 1" group="1" name="panel" material="MatDarkWood"/>
                   <body name="latch" pos="-0.175 0 -0.025">
-                      <inertial pos="-0.017762 0.0138544 0" quat="0.365653 0.605347 -0.36522 0.605365" mass="0.1" diaginertia="0.0483771 0.0410001 0.0111013" />
+                      <!-- No tongue or rear spindle. Estimate COM and inertia from equal-density box cores in mm
+                           (center / half-sizes). Lever (85,-100,0)/(60,14,19), shaft (0,-62.5,0)/(17,60,17). -->
+                      <inertial pos="0.0407387387387387 -0.080472972972973 0" mass="0.1" fullinertia="0.000111497254281308 0.000253628189270351 0.000343558236344453 0.0000795506452398344 0 0" />
                       <geom fromto="0 0 0 0 -0.125 0" size="0.025" type="cylinder" group="1" name="handle_base" material="MatMetal"/>
                       <geom size="0.075 0.015 0.02" pos="0.075 -0.10 0" type="box" group="1" name="handle" material="MatMetal"/>
                       <!-- Don't render the door handle site by default -->
diff --git a/robosuite/models/assets/objects/door_lock.xml b/robosuite/models/assets/objects/door_lock.xml
index 5337073f..3507bcca 100644
--- a/robosuite/models/assets/objects/door_lock.xml
+++ b/robosuite/models/assets/objects/door_lock.xml
@@ -19,11 +19,16 @@
               <geom size="0.03 0.3" pos="0.555 0 0" type="cylinder" rgba="1 1 1 1" group="0" name="r_frame"/>
               <geom size="0.03 0.3" pos="0.045 0 0" type="cylinder" rgba="1 1 1 1" group="0" name="l_frame"/>
               <body name="door" pos="0.3 0 0">
-                  <inertial pos="0.0296816 -0.00152345 0" quat="0.701072 0 0 0.713091" mass="2.43455" diaginertia="0.0913751 0.0521615 0.043714" />
+                  <!-- Two equal plates (half-sizes 110, 4.5, 115 mm), centered 13.5 mm either side
+                       of the COM along y. Leave room for independent 2% inertia perturbations. -->
+                  <inertial pos="0.0296816 -0.00152345 0" mass="2.43455" fullinertia="0.011192437866666669 0.020551659583333336 0.01027948161666667 0 0 0" />
                   <joint name="hinge" pos="0.255 0 0" axis="0 0 1" range="0.0 0.4" damping="1" frictionloss="1" limited="true"/>
                   <geom size="0.22 0.02 .29" type="box" friction="1 1 1" group="0" name="panel" material="MatDarkWood"/>
                   <body name="latch" pos="-0.175 0 -0.025">
-                      <inertial pos="-0.017762 0.0138544 0" quat="0.365653 0.605347 -0.36522 0.605365" mass="0.1" diaginertia="0.0483771 0.0410001 0.0111013" />
+                      <!-- Grip-weighted handle. Estimated box cores in mm (center / half-sizes) and mass.
+                           Grip (120,-100,0)/(29,14,19) 85 g, tongue (-44,50,0)/(16,11,22) 5 g,
+                           spindle (0,-30,0)/(17,65,17) 10 g. -->
+                      <inertial pos="0.0998 -0.0855 0" mass="0.1" fullinertia="0.00017231166666666672 0.0002748926666666667 0.0004232076666666667 0.00017771 0 0" />
                       <joint name="latch_joint" pos="0 0 0" axis="0 1 0" range="-1.57 1.57" frictionloss="0.1" damping="0" limited="true" springref="0" stiffness="1" />
                       <geom fromto="0 0.0625 0 0 -0.125 0" size="0.025" type="cylinder" group="0" name="handle_base" material="MatMetal"/>
                       <geom size="0.075 0.015 0.02" pos="0.075 -0.10 0" type="box" group="0" name="handle" material="MatMetal"/>
diff --git a/tests/test_environments/test_door_inertia.py b/tests/test_environments/test_door_inertia.py
new file mode 100644
index 00000000..be662c4c
--- /dev/null
+++ b/tests/test_environments/test_door_inertia.py
@@ -0,0 +1,40 @@
+"""Check that the compiled door mass properties respect the size of each part."""
+
+from itertools import product
+
+import mujoco
+import numpy as np
+import pytest
+
+from robosuite.models.objects import DoorObject
+
+
+@pytest.mark.parametrize("lock", [True, False])
+def test_door_inertia(lock):
+    door = DoorObject(name="Door", lock=lock)
+    model = door.get_model()
+
+    # For each body axis, E[x²] = (trace(I)/2 - Ixx)/mass + COM_x².
+    # Use body axes even when the principal axes have rotated.
+    for name in (door.door_body, door.latch_body):
+        body = model.body(name)
+        rotation = np.empty(9)
+        mujoco.mju_quat2Mat(rotation, body.iquat)
+        if name == door.door_body:
+            extent = model.geom("Door_panel").size
+        else:
+            # Conservative bounds include the slightly tilted tongue and tip.
+            extent = [0.15, 0.125, 0.026]
+            if not lock:
+                # The fixed handle has no material behind the panel.
+                assert -0.125 <= body.ipos[1] <= 0
+
+        # DynamicsModder varies the three moments and mass independently by 2%.
+        # Variance numerators are linear, so extrema occur at corners. The
+        # smallest mass gives the largest spread for any nonnegative numerator.
+        for scale in product((0.98, 1.02), repeat=3):
+            inertia = body.inertia * scale
+            variance = (inertia.sum() / 2 - inertia) / (0.98 * body.mass[0])
+            assert np.all(variance >= 0)
+            second = rotation.reshape(3, 3) ** 2 @ variance + body.ipos**2
+            assert np.all(second <= np.square(extent))
```

## upstream_status
`git -C pjl/fixes/runs/upstream fetch origin master` and `git -C pjl/fixes/runs/upstream rev-parse FETCH_HEAD` gave 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. No movement or rebase. `git -C sim/robosuite log -3 --oneline -- robosuite/models/assets/objects/door{,_lock}.xml` and the tag comparison in `evidence/fixed0.json` trace the copied parameters. `git -C sim/robosuite show --stat --oneline c6e39c99` shows the Sawyer asset change `c6e39c99`.

No matching fix found. Searched title and body across states via GitHub search (issues in `evidence/issues.json`, PRs via `python3 -B "$E/search.py"` in `evidence/pr-search.txt`). For robosuite the terms were door, latch, inertia and drag. For MuJoCo they were door inertia, latch, fluid inertia and fullinertia. [Door #384](https://github.com/ARISE-Initiative/robosuite/issues/384) concerns a helper comment. [Panda #853](https://github.com/ARISE-Initiative/robosuite/issues/853) and [#855](https://github.com/ARISE-Initiative/robosuite/pull/855) concern a pad with a similar air effect. [MuJoCo #1801](https://github.com/google-deepmind/mujoco/issues/1801) concerns the reference point, [#2931](https://github.com/google-deepmind/mujoco/issues/2931) the fluid model and [#2965](https://github.com/google-deepmind/mujoco/pull/2965) its derivatives.

## tests
Run commands from the workspace root. The first submission's unmodified upstream suite and search results still apply. The return used the existing scene clone in `runs/sim` with the first patch staged, verified against the original diff before applying the branch delta. For a fresh clone, apply the complete branch diff once, as below.

```bash
F=pjl/fixes/door-F02
R=$F/runs
D=$R/return
E=$F/evidence
C=pjl/cases/door-R02
U=pjl/fixes/runs/upstream
PIN=5ce6643f3092639d08f7b0f90ed1c6a84f50552c
RUN="python3 -B sim/tools/run.py"
PY=$($RUN --python)
VIDEO="python3 -B sim/tools/video.py"
CAPRUN="python3 -B sim/tools/execution.py"
export HOME="$PWD/$R/tmp" TMPDIR="$PWD/$R/tmp"
mkdir -p "$TMPDIR"
git -C "$U" diff --check "$PIN" HEAD
git -C "$U" diff "$PIN" HEAD > "$R/branch.diff"
# Fresh setup only
$RUN --clone "$R/pristine" --base "$C/base.diff"
python3 -B "$E/suite.py" "$R/pristine" > "$R/before.log" 2>&1
$RUN --clone "$R/sim" --base "$C/base.diff"
git -C "$R/sim" apply --index "$PWD/$R/branch.diff"
# For the return instead, with the prior patch staged
# git -C "$U" diff 2be9757c HEAD > "$D/revision.diff"
# git -C "$R/sim" apply --index "$PWD/$D/revision.diff"
git -C "$R/sim" add -A
git -C "$R/sim" diff --cached pjl-base > "$F/fix.diff"
git -C "$R/sim" diff --cached pjl-pinned > "$F/current.diff"
cmp "$F/fix.diff" "$R/branch.diff" && cmp "$F/current.diff" "$R/branch.diff"
bash "$E/key.sh" > "$R/key.log" 2>&1
old=$(python3 -B -c "import json;print(json.load(open('$D/prior/runs/fixed0/run.json'))['export'])")
# Expected failure on the archived first submission
TEST_PATH="$U/tests/test_environments/test_door_inertia.py" python3 -B "$E/suite.py" "$old" > "$D/focus.returned" 2>&1
bash "$E/style.sh" > "$R/style.log" 2>&1
python3 -B "$E/suite.py" "$U" > "$R/after.log" 2>&1
```

The pinned interpreter and existing dependencies in `pjl/fixes/door-F01/runs/deps` run the upstream pytest suite, with EGL, JIT disabled and a 4608 MiB RSS guard under the slot and capped launcher in `suite.py`. Timing uses the normal simulator settings. See CONTRIBUTING.md, .github/workflows/run-tests.yaml, .pre-commit-config.yaml and pyproject.toml in the clone.

The pin had 261 passed, 0 failed and 61 skipped. The revised branch had 263 passed, 0 failed and 61 skipped. Both suites reported 121 Python warnings (`runs/before.log` and `runs/after.log`). CI Flake8 reported zero errors. Advisory findings stayed at 564. Black and isort both returned 1 on each checkout for the same unchanged `robosuite/models/grippers/suction_gripper.py` only (`runs/style.log`). No changed file was flagged. The branch passes `git diff --check`.

`key.sh` runs the new regression against each source tree. Both variants fail at the pin and both pass on the revision (`focus.before`, `focus.after`). The new test also fails on both variants of the first submission, using its archived export (`focus.returned` in `runs/return`). For each moving body the test checks nonnegative principal variances at all eight corners of the inertia interval and the largest second moments at minimum mass. It projects through the compiled principal axes and adds the squared center offsets. The unlocked center must also be on the handle side. The earlier test checked only unperturbed properties.

## generality
`git -C sim/robosuite grep -n -E 'DoorObject|door(_lock)?\.xml|0\.0483771|0\.0913751' -- '*.py' '*.xml'` locates both assets, one factory and one task (`evidence/survey.txt`). The automatic condition is loading one of those assets. DoorObject selects it by `lock` in models/objects/xml_objects.py, and environments/manipulation/door.py passes `use_latch`. This works for custom object names, independent of robot or policy. No shared options, randomization defaults or code paths change. Previously saved XML keeps its own parameters. The support calculation assumes the supplied geometry. External scaling or overrides would need separate checks.

`cost.py` invokes `spread.py` or `iiwa.py` in a fresh process on each export. See `spread.json` for state hashes, action digests and full-run metrics. Repeated runs hash the initial state and each integration step. Lift and Stack each use 80 actions from a seeded uniform generator. The extra Panda and Sawyer Door tasks use 200 seed-0 actions, with the gripper opening after action 160 in the release test. The IIWA experiment uses 200 hold commands with the door initially ajar and the spring loaded. Every spread run finished without solver warnings.

| Task | Applies | Observed result at 2 ms |
|---|---|---|
| Door, Panda locked | Both bodies | Seeds 0, 1 and 2 all succeed. Final hinge 0.402647, 0.402614, 0.402584 → 0.404209, 0.404159, 0.404112 rad. |
| Door, Panda release | Both bodies | Final hinge 0.21624 → 0.39071 rad. Release and restart checks below. |
| Door, Sawyer locked | Both bodies | Hinge entry 0.235763 → 0.145941 kg·m². The commands miss the lever on both sides. Peak solver iterations 5 on each. |
| Door, IIWA locked | Both bodies | The original swings past the success threshold after hitting the frame. Revised model never hits it. Final hinge 0.38570 → 0.25182 rad. |
| Door, Panda unlocked | Panel and fixed handle | Both succeed, ending at 0.40301 → 0.40473 rad. Peak solver iterations 8 on each. |
| Lift, Panda | Neither | Identical 2000-step histories, SHA-256 prefix `8902a3a8cdcb2e09`. |
| Stack, Sawyer | Neither | Identical 2000-step histories, SHA-256 prefix `6282eaafd9e76494`. |

The inactive random policies fail the tasks on both versions. The hashes check the entire trajectories independent of task success.

**Variation.** The inertia and mass multipliers in `robosuite/utils/mjmod.py` (DynamicsModder constructor, randomize and mod_inertia) and `wrappers/domain_randomization_wrapper.py` are independent. For a principal moment Iᵢ, the variance numerator is ΣI/2 − Iᵢ. Its extrema are at interval corners. For nonnegative numerators, variance is largest at minimum mass. Projection into body axes uses squared direction cosines. The panel's axes are aligned up to permutation and signs.

```bash
bash "$E/support.sh" > "$D/support-final.log" 2>&1
bash "$E/release.sh" > "$D/release.log" 2>&1
python3 -B "$D/summarize.py" release
```

`support-fixed0.txt` checks renamed objects with both lock settings. Across all independent ±2% mass and principal inertia variations, the smallest panel principal variance is 0.0000160654 m² and its maximum raw thickness second moment is 0.00037131 m², below 0.0004. RMS distance ranges from 4.288 to 19.270 mm. Minimum handle principal variances are 0.0000322962 m² locked and 0.0000362428 m² unlocked.

For every varied panel one can still construct disjoint internal plates. Let c be its y center in mm, L = 19.5 + c and R = 19.5 − c. Use two uniform plates of 0.5 mm half-thickness at offsets −sL and +sR with respective fractions R/(L+R) and L/(L+R). Set s² = (Vᵧ − 0.5²/3)/(LR) for central variance Vᵧ in mm². The offsets give zero mean and variance s²LR. Use half-widths √(3Vₓ) and √(3V_z) around the specified x and z means. The scales range from 0.20564 to 0.98800. The plates have at least 7.02 mm between them, half-widths at most 113.47 and 118.43 mm and at least 66.21 mm clearance from the nominal spindle cylinder. These are existence witnesses for varying inertia, separate from the nominal plates below. Random body pose changes do not affect the panel-local bounds. Arbitrary relative pose changes can affect assembly clearances.

`randomize.py` also runs the reviewer's 100 draws per variant per method with NumPy seed 52. In the isolated test only inertia varies. The wrapper uses its stock dynamics settings with visual randomizers off. See `evidence/draws-*.json`, `runs/return/release.log` and the first review's `runs/review/variation.txt`. Each count pair below is triangle failures / outside the faces.

| Model | Isolated locked | Isolated unlocked | Wrapper locked | Wrapper unlocked |
|---|---:|---:|---:|---:|
| Pin | 0 / 96 | 0 / 96 | 0 / 97 | 0 / 99 |
| Returned | 36 / 22 | 36 / 22 | 37 / 14 | 33 / 25 |
| Revised | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

## cost
```bash
python3 -B "$E/cost.py" 5 > "$R/cost.log" 2>&1
python3 -B "$E/cost_report.py"
python3 -B "$D/extend.py" 12 20 32 > "$D/extend.log" 2>&1
python3 -B "$D/summarize.py" cost
```

All groups start with five baseline → revised pairs, interleaved, one simulation at a time. `cost.py` calls `$RUN --seed N --no-log --base "$C/base.diff" --out DIR` with and without `--diff "$F/fix.diff"` and uses `run.json` wall_s and peak_rss_mb. The configured ten distinct seeds are unavailable. The scene accepts 0, 1 and 2, so every existing input was used. For the spread the parent times a fresh process on each logged export under the shared slot via `execution.capped`, including startup, imports, reset, full rollout, hashing and exit. Peak RSS uses RUSAGE_CHILDREN for that isolated invocation. Locked, unlocked, spring-loaded IIWA and gripper release cover the active models and phases. Lift and Stack are inactive controls. Fine-step replays and static probes are diagnostics, separate from end-to-end costs.

Tables give medians [minimum, maximum], percentage change in medians and every pair (index starts at zero). Noise is the same-side spread. To check the uncertainty near the +5% limit, `cost_report.py` also gives the 95th percentile of the change in medians from 5000 paired bootstrap resamples with seed 17, stratified by seed in the combined row. Use this as a noise check. `extend.py` adds pairs when the median or that upper estimate reaches 5%. It reuses completed pairs in `runs/cost` and drops none. Use a fresh output tree for independent runs.

The first five pairs on seed 0 measured +5.06% with a +10.53% upper estimate. At 12 pairs these became +2.61% and +5.33%. At 20 pairs they became +1.21% and +3.00%. The release upper estimate went from +5.56% to +2.62% at 12 pairs. See `runs/return/cost-{5,12,20}.md` and `extend.log`. All other groups stayed at five pairs. The equally weighted initial scene result was +0.37%. With every observation included, the 30 scene pairs give +0.65% wall time and equal median RSS. Across all 67 pairs the largest group increase is +2.21% for locked Sawyer. All median increases and resampled upper estimates are below +5%.

These are new constants in the same four inertial elements. No new bodies, constraints, degrees of freedom, buffers or work per step were added. Contact counts and solver iterations can change with the trajectory. The interleaved runs show no resolved memory penalty. The inactive controls have identical states and their peak RSS medians lie within repeat variation.

| Environment | Pairs | Before s | After s | Δ | p95 Δ | Before MiB | After MiB | Δ |
|---|---:|---|---|---:|---:|---|---|---:|
| Lift-Panda | 5 | 4.2038 [4.0312, 4.3469] | 4.0447 [3.9949, 4.249] | -3.78% | +0.02% | 760.3 [746, 776.6] | 758 [747.2, 766] | -0.30% |
| Locked-IIWA | 5 | 5.5298 [5.2334, 5.6668] | 5.4163 [5.1615, 5.6354] | -2.05% | +2.19% | 900.1 [888.4, 932.3] | 890.7 [884.6, 904.6] | -1.04% |
| Locked-Sawyer | 5 | 6.2637 [6.1349, 6.4725] | 6.402 [6.1494, 6.7748] | +2.21% | +4.67% | 934.9 [918.8, 940] | 921.4 [918.9, 928.3] | -1.44% |
| Release-Panda | 12 | 6.1292 [5.8971, 6.5699] | 6.1577 [5.9025, 6.3972] | +0.46% | +2.62% | 747.05 [739.4, 779.3] | 749.35 [738.3, 776.4] | +0.31% |
| Stack-Sawyer | 5 | 4.2339 [4.204, 4.3671] | 4.2813 [4.1571, 4.3175] | +1.12% | +1.97% | 927.1 [922.1, 938.5] | 926.6 [917.5, 979.9] | -0.05% |
| Unlocked-Panda | 5 | 6.1947 [5.8773, 6.3819] | 6.1373 [6.1146, 6.1918] | -0.93% | +4.42% | 749.9 [747.7, 750.8] | 748.6 [739.8, 759.4] | -0.17% |
| seed0 | 20 | 5.38 [5.26, 5.98] | 5.445 [5.14, 5.88] | +1.21% | +3.00% | 747.35 [741.7, 776.4] | 749.6 [741, 771.3] | +0.30% |
| seed1 | 5 | 5.47 [5.34, 5.6] | 5.39 [5.04, 5.47] | -1.46% | -0.37% | 753.3 [741.4, 770.3] | 747.8 [743.8, 766.9] | -0.73% |
| seed2 | 5 | 5.32 [5.11, 5.42] | 5.31 [5.03, 5.65] | -0.19% | +4.24% | 753 [742.8, 765] | 750.8 [743.1, 767] | -0.29% |
| Door (all) | 30 | 5.38 [5.11, 5.98] | 5.415 [5.03, 5.88] | +0.65% | +1.69% | 749.6 [741.4, 776.4] | 749.6 [741, 771.3] | +0.00% |

| Run | Wall seconds before / after | Peak MiB before / after |
|---|---|---|
| Lift-Panda 0 | 4.3469 / 4.249 | 776.6 / 764.5 |
| Lift-Panda 1 | 4.0509 / 3.9949 | 761.8 / 747.2 |
| Lift-Panda 2 | 4.271 / 4.1105 | 754.3 / 758.0 |
| Lift-Panda 3 | 4.2038 / 4.0447 | 746.0 / 766.0 |
| Lift-Panda 4 | 4.0312 / 4.032 | 760.3 / 755.9 |
| Locked-IIWA 0 | 5.2334 / 5.1615 | 900.1 / 894.3 |
| Locked-IIWA 1 | 5.343 / 5.4598 | 888.4 / 890.7 |
| Locked-IIWA 2 | 5.6668 / 5.2764 | 891.0 / 887.0 |
| Locked-IIWA 3 | 5.5298 / 5.4163 | 906.3 / 884.6 |
| Locked-IIWA 4 | 5.5831 / 5.6354 | 932.3 / 904.6 |
| Locked-Sawyer 0 | 6.1582 / 6.402 | 934.9 / 926.0 |
| Locked-Sawyer 1 | 6.2637 / 6.3348 | 932.8 / 921.4 |
| Locked-Sawyer 2 | 6.1349 / 6.1494 | 935.7 / 919.3 |
| Locked-Sawyer 3 | 6.4725 / 6.7748 | 918.8 / 928.3 |
| Locked-Sawyer 4 | 6.3144 / 6.502 | 940.0 / 918.9 |
| Release-Panda 0 | 5.9336 / 5.9025 | 749.3 / 748.1 |
| Release-Panda 1 | 6.527 / 6.1456 | 741.3 / 747.5 |
| Release-Panda 2 | 6.1907 / 6.2287 | 743.1 / 768.2 |
| Release-Panda 3 | 6.1484 / 6.1697 | 749.6 / 776.4 |
| Release-Panda 4 | 6.0603 / 6.3972 | 745.0 / 744.2 |
| Release-Panda 5 | 6.2524 / 6.0743 | 761.4 / 738.3 |
| Release-Panda 6 | 6.3523 / 6.1245 | 779.3 / 753.7 |
| Release-Panda 7 | 6.1101 / 6.1144 | 778.7 / 742.0 |
| Release-Panda 8 | 5.8971 / 6.3674 | 749.1 / 761.4 |
| Release-Panda 9 | 6.0204 / 6.1916 | 739.4 / 751.9 |
| Release-Panda 10 | 6.0229 / 6.1053 | 743.7 / 747.2 |
| Release-Panda 11 | 6.5699 / 6.2226 | 742.9 / 750.6 |
| Stack-Sawyer 0 | 4.2186 / 4.1571 | 931.6 / 926.6 |
| Stack-Sawyer 1 | 4.204 / 4.2813 | 927.1 / 979.9 |
| Stack-Sawyer 2 | 4.2339 / 4.3175 | 938.5 / 917.5 |
| Stack-Sawyer 3 | 4.2703 / 4.3129 | 925.7 / 927.1 |
| Stack-Sawyer 4 | 4.3671 / 4.266 | 922.1 / 923.3 |
| Unlocked-Panda 0 | 5.8773 / 6.1373 | 750.8 / 756.9 |
| Unlocked-Panda 1 | 6.115 / 6.1146 | 747.9 / 748.6 |
| Unlocked-Panda 2 | 6.3819 / 6.1918 | 750.4 / 759.4 |
| Unlocked-Panda 3 | 6.1947 / 6.1325 | 747.7 / 742.0 |
| Unlocked-Panda 4 | 6.2644 / 6.1707 | 749.9 / 739.8 |
| seed0 0 | 5.32 / 5.88 | 744.5 / 752.6 |
| seed0 1 | 5.32 / 5.32 | 741.7 / 760.9 |
| seed0 2 | 5.34 / 5.81 | 746.1 / 753.8 |
| seed0 3 | 5.39 / 5.61 | 742.8 / 747.8 |
| seed0 4 | 5.47 / 5.35 | 746.7 / 741.0 |
| seed0 5 | 5.55 / 5.65 | 748.9 / 745.5 |
| seed0 6 | 5.3 / 5.49 | 751.4 / 742.4 |
| seed0 7 | 5.27 / 5.28 | 742.9 / 771.3 |
| seed0 8 | 5.35 / 5.14 | 772.3 / 743.4 |
| seed0 9 | 5.5 / 5.36 | 744.6 / 753.9 |
| seed0 10 | 5.39 / 5.53 | 747.9 / 768.3 |
| seed0 11 | 5.39 / 5.67 | 753.8 / 747.0 |
| seed0 12 | 5.98 / 5.49 | 776.4 / 750.8 |
| seed0 13 | 5.74 / 5.42 | 752.1 / 744.6 |
| seed0 14 | 5.6 / 5.82 | 755.3 / 747.0 |
| seed0 15 | 5.26 / 5.33 | 741.9 / 749.7 |
| seed0 16 | 5.32 / 5.41 | 755.2 / 741.7 |
| seed0 17 | 5.4 / 5.43 | 746.8 / 763.8 |
| seed0 18 | 5.37 / 5.38 | 760.5 / 749.5 |
| seed0 19 | 5.3 / 5.46 | 742.2 / 755.3 |
| seed1 0 | 5.47 / 5.04 | 741.4 / 743.8 |
| seed1 1 | 5.6 / 5.47 | 767.8 / 747.8 |
| seed1 2 | 5.34 / 5.31 | 770.3 / 754.6 |
| seed1 3 | 5.48 / 5.39 | 747.2 / 744.3 |
| seed1 4 | 5.45 / 5.43 | 753.3 / 766.9 |
| seed2 0 | 5.11 / 5.03 | 742.8 / 750.8 |
| seed2 1 | 5.24 / 5.37 | 753.0 / 759.7 |
| seed2 2 | 5.32 / 5.24 | 757.3 / 749.2 |
| seed2 3 | 5.35 / 5.31 | 765.0 / 743.1 |
| seed2 4 | 5.42 / 5.65 | 750.3 / 767.0 |

## correctness
**Mass model.** The [task](https://robosuite.ai/docs/modules/environments.html#door-opening) specifies no calibrated door. The case's [comparison asset](https://raw.githubusercontent.com/Farama-Foundation/D4RL/master/d4rl/hand_manipulation_suite/assets/DAPG_door.xml) has different geometry and mass. Treat the original centers and moments as estimates. For each internal box with half-sizes h and center displacement d from the assembly center, sum the mass fraction times [diag(h²/3) + ddᵀ] to obtain covariance V. Central inertia is m [trace(V) Id − V]. See [Wensing et al., pp. 4–6](https://arxiv.org/pdf/1701.04395#page=4), case equations 1–8, `python3 -B "$E/layouts.py"`, `fixed0.json` and `free-fixed0.json`. Internal parts represent the mass, the remaining shell is taken as light. These are feasible estimates selected with numerical sensitivity checks. No commercial design or measured load is implied.

- Panel. Keep its 2.43455 kg mass and center. The two nominal plates have half-sizes (110, 4.5, 115) mm at ±13.5 mm along y from that center. A broad uniform plate is very close to the triangle boundary. Here the nominal thickness variance is 189 mm². Independent moment changes move it by up to 2% of trace(V) at fixed mass. Reducing the in-plane spread and putting material on both sides leaves room on both sides of the admissible interval. The old worst triangle gap was −0.0032931 kg·m². The new one is +0.0000797883.
- Rotating handle. Keep 0.1 kg. Use 85 g in the grip near the hand, 5 g in the tongue and 10 g in the spindle. The fit assumes a weighted grip and a light hollow mechanism. The effective box densities are 1377, 161 and 67 kg/m³. The resulting center (99.8, −85.5, 0) mm replaces the borrowed (−17.762, 13.8544, 0) mm. The original center is feasible in isolation. Keeping it strongly favors rear ballast. The tests below explain moving it. This change affects gravity, coupling and velocity at the center as well as the inertia.
- Fixed handle. Its shorter shaft ends at y = 0 and there is no rear tongue. The old positive y center is impossible. Keep the first submission's equal effective density shaft and lever model, giving (40.739, −80.473, 0) mm at 0.1 kg. There is no spring return or spindle DOF here.

`layouts.verify` checks corners against the compiled convex primitives including tilts, intra-body gaps, mass, first moments, positive moments and the reconstructed central tensors. In the locked assembly the smallest surface margin is 0.47655 mm and gaps within a body are at least 11 mm. The plates avoid the entire spindle cylinder along x by 69.6816 mm or more. The other cores stay at least 22.523 mm from the plates in y. Both arguments hold throughout rotation about y and the hinge moves both bodies together. The unlocked assembly uses the same panel exclusion and lever separation check. Tensor component errors are below 10⁻¹⁰ kg·m².

**Joint and air measurements.** `key.sh` runs seed 0 from the case base and again with `--diff "$F/fix.diff"`. The key script checks identical actions, times, masses, shapes, joint and solver inputs, air properties and all other body inertials. It reuses the case's independent projections and torque balance. At the original −159.249 rad/s², the spindle term changes from −2.80607 to −0.20239 N·m, under the 0.3691 magnitude bound. The 0.1(0.150² + 0.026²) = 0.0023176 kg·m² ceiling comes from case equation 1. The original pad torque of −1.77565 N·m at 8.726 s is a separate contribution.

`evidence/fixed0.json` gives the following measurements. Each swap replaces that body's central tensor and, for the latch, its center. Positions and velocities of the joints are identical across each row. Hinge and spindle entries use kg·m². Air torques use μN·m.

| Quantity | Pin | Latch only | Panel only | Both |
|---|---:|---:|---:|---:|
| Hinge at reset | 0.235763 | 0.179375 | 0.202329 | 0.145941 |
| Spindle at reset | 0.017620666 | 0.001270897 | 0.017620666 | 0.001270897 |
| Spindle air at 5.722 s | −49399.87 | −5.497 | −49399.87 | −5.497 |
| Hinge air at 6.022 s | +35826.63 | +4.100 | +35826.63 | +4.101 |
| Panel air on hinge at 6.622 s | −79.04 | −79.04 | −14.80 | −14.80 |

Panel RMS distance falls from 30.516 to 13.832 mm within the 20 mm faces. The longest latch air proxy side falls from 2.16715 to 0.21815 m. The panel proxy sides are 0.04762, 0.220 and 0.230 m. An equivalent uniform box can be thicker than the geometry when material sits near the faces. The projection agrees with the air-on minus air-off passive torque to 10⁻¹² N·m. Dry passive terms agree to the same tolerance. Gravity is in bias and does change. These numbers correct the inputs to the documented approximation. They do not establish a physical drag curve.

For the unlocked handle, `free.py` on both exports at a common hinge angle 0.2 rad and speed 1 rad/s gives hinge inertia 0.235763 → 0.150027 kg·m², fluid torque −0.232801 → −0.000519 N·m and dry passive torque −0.1 N·m on both. Joint, mass, surface and contact parameter hashes agree. See `free-{base0,fixed0}.json`.

**Lock and gravity.** In `support.sh`, starting from reset under gravity, spindle torque at reset changes from −0.017425 to +0.097904 N·m. This is just below the 0.1 N·m friction-loss setting. MuJoCo's soft friction permits motion. After 5 s with zero control, latch angle is −0.00451 → +0.09600 rad. Maximum absolute hinge motion before the pull stays below 0.000013 rad on the patch. Applying 1 N·m at the hinge for the next second brings the tip against the frame on both versions. The peak hinge is 0.01692 → 0.01758 rad at 2 ms and 0.01711 → 0.01782 at 0.25 ms. The return angle changes, but the door stays locked.

In a separate free swing, an IIWA setup starts at hinge 0.25 rad and latch 1.2 rad. The first 0.25 s has no door contact and no warning. In `iiwa-{base0,fixed0}.jsonl` peak speed is 3.415 → 28.720 rad/s at 2 ms and 3.409 → 28.704 at 0.125 ms. Corrected peak kinetic energy is 0.5241 and 0.5234 J respectively, from 0.72 J initial spring energy. Total energy of the two moving bodies including gravity and spring never exceeds initial energy. The faster unloaded swing persists on refinement.

**Why move mass to the grip.** The reviewer reproduced a momentary loss of pad contact. At 8.312 s on the first submission, the spring accelerated the latch at −9274 rad/s². As the next contact began the pad was already 3.098 mm inside the handle. The eventual 7.512 mm overlap was almost the 8 mm short dimension of the pad. This was a numerical artifact (`runs/review/notes.md`, `restart.txt` and `coarse-fixed0-145.json`). At fixed torque the one-step velocity change scales inversely with the spindle entry. Moving mass outward increases that entry within the radius limit. The center also moves toward the hand, making gravity oppose the spring near the loaded pose.

I screened box layouts by swapping compiled inertials in private instances on the pin's export and recomputing model constants. The end loading and contact alternatives are diagnostics. Only the branch XML is used below for the final comparisons. Commands for the comparisons cited here follow.

```bash
bash "$D/try.sh" inner,ends,fit,outer none release,held 1
bash "$D/try.sh" inner i=0.7,i=0.4,i=0.01,r=0.004,r=0.03,r=0.04,d=0.02,d=0.05,d=0.1 release 1
bash "$D/try.sh" L120-85,L130-80,L115-85,L125-82,L110-85 none release 1,16
```

In `screen2.log` with the new panel, preserving the old center gave release / held peak depths of 7.535 / 0.710 mm for the returned compact latch, 3.200 / 3.152 for the demo latch, 1.521 / 1.742 for the distal layout and 0.906 / 1.023 for the end weights. End weights still gave 3.205 rad/s peak speed during held return. In `screen3.log` changing the handle time constant to 4 ms or adding 0.1 N·m·s/rad joint damping to the compact design left 3.851 or 4.602 mm release depth. Neither change is in the fix.

`screen9.log` compares grip centers and mass fractions. The 120 mm, 85% design improved agreement in peak depth, impulse and final hinge over the 115 mm, 85% design and kept the gravitational torque at reset below the specified friction loss. At 115 mm, the final hinge was 0.34103 vs 0.38492 rad at 2 vs 0.125 ms. At 120 mm it was 0.39071 vs 0.39092. This is a choice among feasible estimates, with no claim of a unique physical layout or a desired success flag.

**Opening at 8 s.** `release.sh` uses each export and verifies the packed state against its log after the first 160 commands. Only the remaining gripper commands in private copies become −1. The arm commands, 50 ms policy period and 2 ms controller period stay fixed. Within each version the state at 8 s is identical at every refinement. The following are maxima over 8–10 s, the integral of the sum of handle normal forces, and the final angles. Speed is absolute spindle speed. Opposing forces both count positively. All warning counts are zero. Inputs, hashes and times are in `grip-{base0,fixed0}.jsonl`.

| Model | Step ms | Depth mm | Speed rad s⁻¹ | Peak N | Impulse N·s | Final hinge rad | Final latch rad | Success |
|---|---|---|---|---|---|---|---|---|
| base0 | 2.0 | 0.1001 | 2.7889 | 43.924 | 8.9864 | 0.216241 | -0.02872 | False |
| base0 | 1.0 | 0.0986 | 2.7815 | 41.097 | 9.0164 | 0.216388 | -0.02926 | False |
| base0 | 0.5 | 0.0986 | 2.7846 | 39.299 | 8.9795 | 0.215479 | -0.02953 | False |
| base0 | 0.25 | 0.0986 | 2.7808 | 37.732 | 8.9627 | 0.218677 | -0.02961 | False |
| base0 | 0.125 | 0.0986 | 2.7817 | 37.261 | 8.9731 | 0.216276 | -0.02972 | False |
| base0 | 0.0625 | 0.0986 | 2.7807 | 36.93 | 8.9894 | 0.215909 | -0.02976 | False |
| fixed0 | 2.0 | 0.5236 | 19.084 | 38.308 | 9.7966 | 0.390713 | 0.09565 | True |
| fixed0 | 1.0 | 0.4107 | 18.9557 | 38.308 | 9.8148 | 0.391011 | 0.09467 | True |
| fixed0 | 0.5 | 0.4107 | 19.0083 | 38.308 | 9.7755 | 0.391037 | 0.09617 | True |
| fixed0 | 0.25 | 0.4107 | 19.008 | 38.308 | 9.7673 | 0.387762 | 0.09647 | True |
| fixed0 | 0.125 | 0.4107 | 19.0063 | 38.308 | 9.768 | 0.390921 | 0.09659 | True |
| fixed0 | 0.0625 | 0.4107 | 19.0075 | 38.308 | 9.7663 | 0.388614 | 0.09668 | True |

Both the excessive modeled air resistance and the excessive inertia have fallen. The revised release leaves the door open at every tested step. The original closes below the success threshold at every step. The change in outcome persists under refinement. The new peak depth is at 8.524 s. At the finest step the peak depth and load occur at the initial state of this test. The rapid negative speed near 8.726 s persists. This makes the whole release comparison more informative than a contact sample alone.

**Identical actuator restart.** `restart.py` saves integration states and control outputs from each coarse run, checks the final pose against the release run, then restarts with identical initial state and identical 2 ms actuator history within each window. All sampled coarse positions reproduce within 10⁻¹⁰. See `restart-{base0,fixed0}.json` for every subdivision through 128, input hashes, contact pairs and warning counts. Windows last 70 ms and cover the original loss of support, the revised maximum depth and the later departure. The figures below include every contact with the lever.

| Model | Start s | Step ms | Depth mm | Speed rad s⁻¹ | Peak N | Impulse N·s |
|---|---|---|---|---|---|---|
| base0 | 8.29 | 2.0 | 0.0491 | 1.2353 | 18.469 | 0.61897 |
| base0 | 8.29 | 0.5 | 0.0491 | 1.1754 | 17.543 | 0.63785 |
| base0 | 8.29 | 0.125 | 0.0491 | 1.1787 | 17.657 | 0.63376 |
| base0 | 8.29 | 0.015625 | 0.0491 | 1.1572 | 17.475 | 0.63371 |
| base0 | 8.5 | 2.0 | 0.0661 | 1.1713 | 38.292 | 0.85821 |
| base0 | 8.5 | 0.5 | 0.0938 | 1.1706 | 37.264 | 0.82959 |
| base0 | 8.5 | 0.125 | 0.0842 | 1.1591 | 37.264 | 0.85247 |
| base0 | 8.5 | 0.015625 | 0.0822 | 1.1562 | 37.169 | 0.8449 |
| base0 | 8.62 | 2.0 | 0.0321 | 1.8237 | 43.924 | 0.24777 |
| base0 | 8.62 | 0.5 | 0.0547 | 1.797 | 42.768 | 0.24328 |
| base0 | 8.62 | 0.125 | 0.0739 | 1.9739 | 44.607 | 0.21797 |
| base0 | 8.62 | 0.015625 | 0.0788 | 1.9649 | 44.385 | 0.22195 |
| fixed0 | 8.29 | 2.0 | 0.3618 | 2.1475 | 13.902 | 0.69127 |
| fixed0 | 8.29 | 0.5 | 0.2195 | 1.6393 | 12.292 | 0.68771 |
| fixed0 | 8.29 | 0.125 | 0.2195 | 1.4354 | 11.872 | 0.68456 |
| fixed0 | 8.29 | 0.015625 | 0.2195 | 1.4834 | 11.962 | 0.68429 |
| fixed0 | 8.5 | 2.0 | 0.5236 | 2.1021 | 17.032 | 0.73064 |
| fixed0 | 8.5 | 0.5 | 0.1334 | 1.3547 | 14.785 | 0.72353 |
| fixed0 | 8.5 | 0.125 | 0.1485 | 1.3547 | 14.785 | 0.72596 |
| fixed0 | 8.5 | 0.015625 | 0.153 | 1.3547 | 14.785 | 0.72675 |
| fixed0 | 8.62 | 2.0 | 0.3978 | 8.6783 | 16.867 | 0.4344 |
| fixed0 | 8.62 | 0.5 | 0.2298 | 8.5254 | 14.987 | 0.4533 |
| fixed0 | 8.62 | 0.125 | 0.1842 | 8.3475 | 14.987 | 0.45734 |
| fixed0 | 8.62 | 0.015625 | 0.1842 | 8.1621 | 15.078 | 0.4604 |

In the returned version the early depth changed from 7.512 to 0.133 mm at 64 subdivisions and the local peak speed from 19.145 to 1.644 rad/s. The revised fit still has measurable sampling error. At 2 vs 0.015625 ms the first-window depth differs by 0.142 mm and the peak speed by 0.664 rad/s. The impulse differs by about 1%. A brief contact force sample or maximum speed during recontact is less accurate than an integrated load. The large excursion that changed the rest of the motion is resolved. The last two windows start on the coarse trajectory and therefore cannot remove errors accumulated before their start.

The largest remaining local depth error is in the 8.500 s restart. Depth is 0.524 vs 0.153 mm at 2 vs 0.015625 ms. Speed changes from 2.102 to 1.355 rad/s and peak normal load from 17.03 to 14.79 N, while impulse changes from 0.73064 to 0.72675 N·s. This residual is material for instantaneous contact estimates. Even the larger depth remains below the revised held trial's 0.771 mm maximum and far below the 8 mm pad thickness.

**Original grasp and held return.** The unchanged episode uses the same 200 actions at 20 Hz, 5000 integration steps and 10 s. Both return reward 1. These commands measure the logs and repeat the original control loop with only physics substeps refined. The 2 ms packed hashes must match the scene runs. The base-only seed-0 closed-loop rows were retained from the first submission. `events.py` independently restarts at logged states 10 ms before peak acceleration and peak summed handle load, repeating every logged actuator output for 2 ms. See `events-{base0,fixed0}.json`, `probe-{old,selected}-main.jsonl`, `convergence.csv`, `check-{old,selected}-{1,2}.jsonl` and `free-{base,fixed}.jsonl`.

```bash
bash "$E/events.sh" > "$R/events.log" 2>&1
bash "$E/probe.sh" old
bash "$E/probe.sh" selected > "$R/selected.log" 2>&1
bash "$E/other_seeds.sh" > "$D/extra.log" 2>&1
bash "$E/unlocked.sh" > "$R/unlocked.log" 2>&1
bash "$E/iiwa_step.sh" > "$D/iiwa-step.log" 2>&1
MUJOCO_GL=disabled $CAPRUN "$PY" "$E/table.py" > "$D/convergence.txt"
$CAPRUN "$PY" "$D/clip.py" > "$D/clip.txt"
python3 -B "$D/summarize.py" held extra
```

| Seed 0 | Pin | Revised |
|---|---:|---:|
| First hinge crossing of 0.3 rad (s) | 7.766 | 7.772 |
| Final / peak hinge (rad) | 0.402647 / 0.402969 | 0.404209 / 0.404949 |
| Minimum / maximum / final latch (rad) | −0.00347 / 1.27468 / 1.00281 | 0 / 1.27058 / 0.95407 |
| Minimum / final finger separation (mm) | 40.378 / 48.244 | 40.584 / 49.580 |
| Peak kinetic energy (J) | 7.86565 | 7.86565 |
| Mechanical / potential energy change (J) | −7.56013 / −7.56017 | −7.62330 / −7.62344 |
| Largest absolute mechanical energy step (J) | 0.07837 | 0.07837 |
| Net actuator work (J) / peak absolute summed power (W) | 63.160 / 72.765 | 63.178 / 72.765 |
| Mean / maximum solver iterations | 1.960 / 9 | 1.844 / 5 |
| Warnings | 0 | 0 |
| Positive load steps / handle contact rows | 3141 / 16345 | 3182 / 17787 |
| Peak single normal / contact force magnitude (N) | 43.03 / 96.22 | 34.80 / 77.81 |

The same finger and pad pairs contact the lever. Actuator work, friction and damping preclude treating this driven episode as an isolated system. The soft hinge limit still allows a small overshoot of 0.4 rad. The latch stays within its range. The following held columns cover 8.5–8.9 s. The preceding columns cover the whole trial. In this table `old` is the pin and `selected` is the revised branch.

| Model | Step ms | Depth mm | Speed rad s⁻¹ | Peak N | Impulse N·s | Final hinge rad | Held depth mm | Held speed rad s⁻¹ | Held peak N | Held impulse N·s |
|---|---|---|---|---|---|---|---|---|---|---|
| old | 2.0 | 0.4867 | 0.7844 | 69.025 | 261.9883 | 0.402647 | 0.2388 | 0.7348 | 69.025 | 19.9502 |
| old | 1.0 | 0.5236 | 0.7842 | 68.946 | 262.0877 | 0.402647 | 0.1257 | 0.7172 | 68.946 | 19.9947 |
| old | 0.5 | 0.5172 | 0.7842 | 66.29 | 262.1694 | 0.402646 | 0.1316 | 0.5882 | 66.29 | 20.0259 |
| old | 0.25 | 0.5298 | 0.7841 | 64.993 | 262.2086 | 0.402646 | 0.1338 | 0.5347 | 64.993 | 20.0439 |
| old | 0.125 | 0.5285 | 0.7841 | 64.821 | 262.2062 | 0.402645 | 0.1342 | 0.5242 | 64.821 | 20.0334 |
| selected | 2.0 | 0.7705 | 0.7703 | 62.365 | 267.2851 | 0.404209 | 0.7359 | 0.4768 | 62.365 | 21.8756 |
| selected | 1.0 | 0.7714 | 0.7707 | 62.28 | 267.2926 | 0.404206 | 0.7354 | 0.4762 | 62.28 | 21.8574 |
| selected | 0.5 | 0.772 | 0.7709 | 62.577 | 267.306 | 0.404204 | 0.7353 | 0.4755 | 62.252 | 21.8484 |
| selected | 0.25 | 0.7722 | 0.771 | 62.67 | 267.3116 | 0.404203 | 0.7352 | 0.4755 | 62.229 | 21.8435 |
| selected | 0.125 | 0.7723 | 0.771 | 62.68 | 267.3187 | 0.404203 | 0.7352 | 0.4753 | 62.217 | 21.8405 |

Compression during the held return is larger than on the pin. It persists with smaller steps as does the increased normal impulse. Contact supports the handle on all 200 steps in that interval. In the 3.728–3.788 s grasp restart, changing 2 to 0.015625 ms gives depth 0.668 → 0.696 mm, speed 0.584 → 0.588 rad/s, peak 29.02 → 28.64 N and impulse 1.296 → 1.293 N·s. The 8.878–8.938 s held restart gives 0.748 → 0.753 mm, 0.169 → 0.176 rad/s, 62.36 → 62.40 N and 3.713 → 3.716 N·s. At the 8.888 s load peak the contacts supply +0.87776 N·m about the spindle, the spring −1.02597, other constraints +0.10000 and negative bias +0.05074. With air and coupling, the residual is below 10⁻⁸ N·m both here and at the 80.57 rad/s² acceleration maximum at 3.738 s.

**Other episodes.** Seeds 1 and 2 both open without warnings at 2, 0.5 and 0.125 ms. For seed 1, maximum summed force at those steps is 69.68, 64.48, 63.39 N on the pin and 61.84, 61.80, 61.78 N on the revision. For seed 2 it is 67.97, 62.70, 62.43 N and 61.31, 61.39, 61.41 N respectively. The revised maximum depth at 2 vs 0.125 ms is 0.767 vs 0.769 mm on seed 1 and 0.764 vs 0.767 mm on seed 2.

**Twisting the welded handle.** The same commands still try to rotate a rigid part. Both models succeed without warnings at all five step sizes. The summed normal peaks at 2 ms are 304.42 → 335.50 N and at 0.125 ms 335.24 → 341.38 N. The difference is much smaller with refinement, and the revised peak varies nonmonotonically with the step. At 2 ms the peak net resultant falls from 140.74 to 139.42 N. Revised impulse is 564.83 vs 563.70 N·s at 2 vs 0.125 ms, depth 0.587 vs 0.582 mm and final hinge 0.404730 vs 0.404727 rad. A brief peak alone would overstate the effect of the new geometry-based mass properties.

**Preloaded IIWA with no pull.** `iiwa_step.sh` extends the free-release check through the 10 s horizon with the same low-level control periods. At 2, 0.5 and 0.125 ms, the original latch touches the frame on the steps ending at 0.270, 0.268 and 0.2675 s. The door rebounds and ends at 0.38570, 0.38631 and 0.38719 rad. The revised assembly avoids the frame and ends at 0.25182, 0.24986 and 0.24934 rad, close to the original 0.25 rad starting position. Neither version warns. The threshold difference persists across refinements. See `iiwa-step-{base,fixed}.jsonl`.

## interactions
No prior fix was approved. The case base is empty and the rejected F01 branch is absent. `key.sh` repeats seed 0 using `$RUN --base "$F/current.diff" --seed 0 --out "$R/current"`. The two patched state hashes are `49605a1f005becb4285d3510ce87ba33bcac417fe87c4abe480e10d173e0efba`. `cmp "$E/fixed0.json" "$E/current.json"` passes, including J = 0.001270897 kg·m², panel RMS 13.832 mm and all isolated air loads. `python3 -B "$D/verify.py" > "$D/verified.txt"` compares the branch diff, both exports, the logs, release controls, randomization results and video digest.

## video
`evidence/key.mp4` is the seed-0 replay from the actual branch diff. The camera, interval and slow motion match the case.

```bash
MUJOCO_GL=egl $VIDEO "$C/runs/as_is" "$R/fixed0" --out "$E/key.mp4" --cam handle --t0 8.5 --t1 8.9 --slow 10 --labels "as is" "fixed"
wc -c "$E/key.mp4"
PJL_CAP_MODE=none pjl/capped.sh ffmpeg -v error -i "$E/key.mp4" -f null -
```

The clip contains 121 frames and 339456 bytes and decodes without error. See `runs/key.log`, `runs/return/more.log` and `runs/return/clip.txt`. Within the clip the largest latch difference is 0.04359 rad at 8.500 s (1.21480 vs 1.17121). The largest difference over the whole episode is earlier, 0.09626 rad at 3.632 s. The changed gravity load also advances the first positive handle normal from 3.716 to 3.632 s. The camera and window were kept fixed as requested.

## balance
Two inertial elements in each asset, explanatory comments and a regression. No runtime code, flag or new parameter. The same plates work for both panels. The handles need separate assumptions because only one has a tongue and spring. Restoring nominal support alone missed both sensitivity to independent perturbations and separation during release. The revised layout trades preservation of the copied latch center for lower release error while keeping the geometry, friction, spring, solver and step fixed. The remaining uncertainty in the mass distribution and brief contact transients matters for users relying on exact trajectories.

## pr_text
Fit Door mass properties to both handle geometries and keep panel inertia valid under randomization

### What this does
- Replace the inherited panel and handle inertials in both Door assets. The 0.1 kg rotating assembly has 0.01762 kg·m² about the spindle, although even a conservative bounding corner permits only 0.002318. The panel would require 30.5 mm RMS distance from its midplane when its faces are 20 mm away.
- Model the panel as two internal plates. Its nominal RMS distance is now 13.8 mm and the full default independent inertia and mass perturbation range stays inside the slab. A broader trial fit sometimes produced a negative principal variance.
- Use a weighted grip and a light tongue and shaft on the rotating assembly, giving 0.001271 kg·m² about the spindle. A trial that kept the inherited center concentrated mass at the tongue. The spring drove that light grip deep into a finger pad during release. The new grip center changes gravity loading. The handle settles about 0.096 rad from zero and still catches the frame. The fixed handle has no rear tongue and needs its own center and inertia.
- These are explicit mass distribution estimates. Both masses, surfaces, joints, contact settings, controllers, global options and the 2 ms step are unchanged. MuJoCo also uses the corrected tensors for its approximate air forces. Existing policies can behave differently, particularly on release. Saved XML retains its parameters.

### How it was tested
- Added a regression for both variants, including the corners of the default ±2% inertia variation. It fails on the old assets and on the initial thin panel trial. Full suite with EGL gave 263 passed, 61 skipped and no failures. The CI Flake8 checks pass. Existing Black and isort findings in suction_gripper.py are unchanged.
- Replayed three fixed Panda episodes on MuJoCo 3.9.0. All opened the door before and after. Peak summed normal force for seed 0 was 69.0 → 62.4 N and reached 62.7 N on the revision at 0.125 ms. Held contact compression increased and persisted on refinement.
- Opened the gripper at 8 s while continuing the same arm motion. On the revision the 2 ms and 0.125 ms replays reached 0.391 rad final hinge angle, with peak overlap 0.524 and 0.411 mm. The unmodified model closed below the success threshold. Short contact peaks remain sensitive to sampling.
- Compared the fixed handle, other arms and an independently preloaded spring. Lift and Stack state histories stayed bit-identical. Interleaved wall times rose 0.65% on Door, with a maximum median increase of 2.21% across the measured environments.

### How to checkout & try? (for the reviewer)
With this branch checked out and robosuite installed, run the regression and inspect the compiled mass properties.

```bash
python -m pytest tests/test_environments/test_door_inertia.py
python - <<'PY'
from robosuite.models.objects import DoorObject
for lock in (True, False):
    door = DoorObject(name="Door", lock=lock)
    model = door.get_model()
    for name in (door.door_body, door.latch_body):
        b = model.body(name)
        print(lock, name, b.mass, b.ipos, b.inertia, b.iquat)
PY
```

## review_answers
1 | Replaced both panel fits, added a corner regression and checked the full independent variation range and both stock randomizers. | generality, evidence/support-fixed0.txt, evidence/draws-*.json, runs/return/release.log
2 | Moved mass into the grip and recomputed its center and tensor. Replayed release, identical-control restarts, grasp, held return and the unloaded lock at the standard step and under refinement. | correctness, evidence/grip-fixed0.jsonl, evidence/restart-fixed0.json, evidence/events-fixed0.json, evidence/probe-selected-main.jsonl, evidence/support-fixed0.txt
