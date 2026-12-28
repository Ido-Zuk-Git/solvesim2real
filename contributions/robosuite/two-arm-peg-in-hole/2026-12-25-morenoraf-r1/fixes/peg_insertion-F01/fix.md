# Fix peg_insertion-F01

## case
peg_insertion-R01; one part (`## parts`: none): the wooden peg and the wooden plate of `TwoArmPegInHole` have sliding friction 1 instead of a wood value.
BASE yes: the demo was the starting point. The value (0.5) and the plate's four boxes are kept. The demo's change of the `CylinderObject` default, which would reach every cylinder, is replaced by a value on this peg only.

## level
Cause: friction is a property of the two parts in contact, and the definitions of these two parts state none. The peg gets the `CylinderObject` default and the plate MuJoCo's default, both 1; the engine takes the larger. The cause lives in the two part definitions.
- engine | change the default 1 or the maximum rule | not acceptable | both are documented behaviour that a model is meant to override ([geom friction](https://mujoco.readthedocs.io/en/stable/XMLreference.html), [contact parameters](https://mujoco.readthedocs.io/en/stable/modeling.html)); not an engine bug, so no engine build was tried.
- simulator core | derive friction from a wood texture for every object | feasible, not chosen | a geom has one friction for all its partners, so this would also change the grip on wood cubes. `evidence/stack.json`: XArm7Gripper has colliding geoms at 0.6 and 0.7 and RethinkGripper at 0, so with the larger-value rule the cube's own 1 sets the grip there today. It would also tie physics to a picture.
- model defaults, `CylinderObject` (the demo) | 0.5 for every cylinder | feasible, not chosen | a global default may change only if it is clearly wrong in general; a cylinder has no material, so 0.5 is no more right than 1 for an unknown one.
- **part definitions** | friction on this peg and this plate | **chosen** | it is where the material is chosen (`greenwood` in `two_arm_peg_in_hole.py`, `red-wood` in `plate-with-hole.xml`) and where robosuite already puts friction for other objects (`can.xml`, `bread.xml`, `square-nut.xml`, the `ToolHang` parts). It is not a per-scene patch: it holds for every robot and configuration of the task.

Parameter rule: it applies without the user setting anything, no global default changes, and the condition is the object itself: this peg, this plate.

## patch
Branch `pjl/peg_insertion-F01` in `pjl/fixes/runs/upstream`, commit 26d37e9f5c303f7078441360c4b070b88b37c95a, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c. The commit's author is a placeholder (`PJL Corrector <pjl-corrector@localhost>`): whoever sends it sets their own (`git commit --amend --reset-author`).
```diff
diff --git a/robosuite/environments/manipulation/two_arm_peg_in_hole.py b/robosuite/environments/manipulation/two_arm_peg_in_hole.py
index bb895f23..efb06446 100644
--- a/robosuite/environments/manipulation/two_arm_peg_in_hole.py
+++ b/robosuite/environments/manipulation/two_arm_peg_in_hole.py
@@ -349,6 +349,7 @@ class TwoArmPegInHole(TwoArmEnv):
             name="peg",
             size_min=(self.peg_radius[0], self.peg_length),
             size_max=(self.peg_radius[1], self.peg_length),
+            friction=[0.5, 0.01, 0.001],  # wood on wood; MuJoCo uses the larger of peg and plate friction
             material=greenwood,
             rgba=[0, 1, 0, 1],
             joints=None,
diff --git a/robosuite/models/assets/objects/plate-with-hole.xml b/robosuite/models/assets/objects/plate-with-hole.xml
index 29ff23ac..f7f5c345 100644
--- a/robosuite/models/assets/objects/plate-with-hole.xml
+++ b/robosuite/models/assets/objects/plate-with-hole.xml
@@ -6,10 +6,10 @@
   <worldbody>
     <body>
       <body name="object">
-        <geom pos="0 0 0" size="0.06 0.17 0.01" type="box" group="0" material="plate_mat" />
-        <geom pos="0.22 0 0" size="0.06 0.17 0.01" type="box" group="0" material="plate_mat" />
-        <geom pos="0.11 0.11 0" size="0.05 0.06 0.01" type="box" group="0" material="plate_mat" />
-        <geom pos="0.11 -0.11 0" size="0.05 0.06 0.01" type="box" group="0" material="plate_mat" />
+        <geom pos="0 0 0" size="0.06 0.17 0.01" type="box" friction="0.5 0.005 0.0001" group="0" material="plate_mat" />
+        <geom pos="0.22 0 0" size="0.06 0.17 0.01" type="box" friction="0.5 0.005 0.0001" group="0" material="plate_mat" />
+        <geom pos="0.11 0.11 0" size="0.05 0.06 0.01" type="box" friction="0.5 0.005 0.0001" group="0" material="plate_mat" />
+        <geom pos="0.11 -0.11 0" size="0.05 0.06 0.01" type="box" friction="0.5 0.005 0.0001" group="0" material="plate_mat" />
       </body>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 -0.02" name="bottom_site"/>
       <site rgba="0 0 0 0" size="0.005" pos="0 0 0.02" name="top_site"/>
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`$UPSTREAM`: `"moved": false`), so the bug is still there.
Related issues and PRs on this value: none found. Searched the repository's issues and PRs on GitHub (2026-12-26; titles read) for friction (29 results), peg (14), wood (4), CylinderObject (2), plate-with-hole (0). Open [PR 888](https://github.com/ARISE-Initiative/robosuite/pull/888) changes torsional friction of other models; its file list contains neither file of this fix.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/peg_insertion-F01 --against 5ce6643f3092 --py $PY --jobs 2` (keep `--jobs 2` to reuse the kept result; output in `evidence/suite.json`):
before 256 passed, 58 skipped, 6 failed, 2 errors; after the same; changed tests: none.
The same 6 failures and 2 import errors occur without the fix, and their causes are in this environment: one test needs `mink`, five need an offscreen OpenGL/EGL context, and two files need `h5py`. `test_all_environments` and `test_env_determinism` are among them, so upstream's own environment tests give no evidence here; `## generality` does.
No new test: it would only repeat two constants, and upstream asked for a standalone test file to be removed from a similar small fix (commit 4abac286, "Remove standalone test file per review").
Style: black 22.10.0 and isort 5.13.2 (versions of `.pre-commit-config.yaml`) pass on the changed Python file.

## generality
Search: `evidence/envs.py` builds 19 environments, 42 environment/robot/configuration combinations, and lists every pair of wood-textured bodies that can touch, with its friction. Commands: `PYTHONHASHSEED=0 MUJOCO_GL=disabled CAP=2G pjl/capped.sh $PY pjl/fixes/peg_insertion-F01/evidence/envs.py without|with OUT.json --shard I 3` for I = 0, 1, 2; merged in `evidence/envs.json`.

| where wood can touch wood | friction before -> after | covered |
|---|---|---|
| `TwoArmPegInHole`: two Panda opposed and parallel, two Sawyer, UR5e + IIWA, Baxter single-robot | 1 -> 0.5 | yes, all five |
| `Stack`: cube on cube (Panda, Sawyer) | 1 -> 1 | no, see below |
| `TwoArmTransport`: trash cube, hammer, bins, lid (Panda, Sawyer) | 1 -> 1 (hammer handle 4, set on purpose for the grasp) | no, see below |
| the other environments | no such pair | nothing to fix |

Why the last two are left alone: their cubes are held by grippers, and a lower cube friction changes the grip (`## level`), which is not a wood-on-wood contact. The peg and plate are fixed to the hands and never gripped. In addition:
- `Stack`: `evidence/stack.py`, a scripted pick and place with a Panda, seeds 0-9: 10 of 10 succeed with cube friction 1 and 10 of 10 with 0.5, so no result flips. The median friction ratio between the cubes is 0.000. It does reach the limit for moments (3 of 10 seeds, with either value), so the motion there is not identical.
- `TwoArmTransport`: `evidence/transport.py`: the trash cube at rest in its bin needs a ratio of 0.0000. A full transport episode was not scripted, so whether 0.5 would flip a result there was not tested.

These pairs still have a friction above dry wood. That is a real but separate inaccuracy, stated in the PR text.

Where the situation does not occur, nothing changes: in the 37 combinations without the peg, all geom frictions and the qpos/qvel trajectories (60 random actions) are bit-identical. In the 5 with the peg, only friction differs; their trajectories are also identical because random actions never bring peg and plate together.
`PYTHONHASHSEED=0` is needed because `NutAssemblySingle` and `PickPlaceSingle` pick their object from `list(<set of str>)` (`nut_assembly.py:601-603`, `pick_place.py:716-718`) and so differ between processes even with a seed, without the fix too (`runs/hash_1.json`, `runs/hash_2.json`). Unrelated to this fix.

## cost
`bash pjl/fixes/peg_insertion-F01/evidence/cost.sh` (holds the full `cost.py` command). The bug occurs in `scene_panda`, `scene_sawyer` and `TwoArmPegInHole_Baxter`, the environments the fix changes. In the others the fix changes nothing (`Stack` and `TwoArmTransport` keep their wood pairs at 1, `## generality`).
`evidence/cost.md`:

pass: run time +0.2 % (98 % interval -4.9 to +4.2 %, limit 5 %) over 13 environments, 406 runs; open: Lift, Stack, ToolHang

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene_panda | 10 | 6.46 | 6.26 | -1.4 % | 1016 | 1027 |
| scene_sawyer | 3 | 6.64 | 6.20 | -5.4 % | 1154 | 1112 |
| TwoArmPegInHole_Baxter | 3 | 1.57 | 1.51 | -2.5 % | 837 | 817 |
| Lift | 40 | 1.21 | 1.24 | +2.6 % | 841 | 837 |
| Stack | 40 | 1.27 | 1.27 | +0.4 % | 833 | 841 |
| NutAssembly | 3 | 1.55 | 1.48 | -4.6 % | 1115 | 1115 |
| PickPlace | 3 | 1.38 | 1.48 | +0.2 % | 1080 | 1085 |
| Door | 35 | 1.26 | 1.26 | +1.5 % | 835 | 832 |
| Wipe | 3 | 1.63 | 1.29 | -23.3 % | 790 | 754 |
| ToolHang | 40 | 1.40 | 1.43 | +3.2 % | 854 | 852 |
| TwoArmLift | 3 | 2.27 | 2.22 | -2.7 % | 1139 | 1157 |
| TwoArmHandover | 10 | 2.17 | 2.17 | +1.4 % | 1095 | 1116 |
| TwoArmTransport | 10 | 2.82 | 2.74 | -0.6 % | 1238 | 1249 |

Open (own interval not settled after 40 pairs each): `Lift`, `Stack`, `ToolHang`. They cannot cost more: the fix does not reach them, their geom frictions are identical with and without the fix, and so are their trajectories (`## generality`), so both sides do the same work. The spread is timing noise of this machine (single pairs of identical work differ by 20 % and more; `Wipe`, also identical, shows -23.3 % on 3 pairs).
Memory: no systematic change; the medians differ by -42 to +21 MB, in both directions.
The fix changes five constants and adds no computation, so there is no cost to reduce.

## correctness
- Key measurement (seed 3, `evidence/contact.csv`; `$RUN --seed 3 --base pjl/cases/peg_insertion-R01/base.diff [--diff pjl/fixes/peg_insertion-F01/fix.diff]`, then the case's `contact.py`): as is, the tip is still 42.78 mm from the hole's centre at the end, with a median friction ratio of 0.779 after 10 s. With the fix it drops in 0.50 s after the slide starts and ends 80.06 mm deep; the median ratio while sliding is 0.487 and the maximum 0.5, the new limit.
- Results, seeds 0-9 with two Panda and two Sawyer: 4 of 20 succeed as is, 20 of 20 with the fix (`runs/seeds/`; as-is values from the case's `runs/flips`). By robosuite's own check: 15 and 20. All 20 state hashes equal those of the demo correction, so the case's flip test (16 of 20, against 3 of 40 for a harmless change) holds for this fix unchanged.
- Physics: `evidence/tilt_env.py` lays the environment's own peg on its own plate, no robot (`evidence/tilt_test.csv`). As is it stays at 44 degrees and slides at 46; with the fix it stays at 26 and slides at 27. Expected: arctan 1 = 45.0 and arctan 0.5 = 26.6. The case's `tilt_test.py` shows no change with this fix, because it builds a bare `CylinderObject`, whose default is deliberately untouched.
- Value: 0.5 is the upper end of clean dry wood on wood, 0.25 to 0.5 ([Engineering ToolBox](https://www.engineeringtoolbox.com/friction-coefficients-d_778.html)), and the textbook static value ([OpenStax, Table 5.1](https://openstax.org/books/college-physics-2e/pages/5-1-friction)). The case also tested 0.62 and 0.70: the same 16 of 20 results change, so the outcome does not hang on the exact value.
- Side effects, seed 3: no solver warnings in either run; maximum solver iterations 8 -> 9; maximum kinetic energy 21.81 J in both; smallest contact distance 0.31 mm in both. Torsional and rolling friction keep their values. Contacts of the peg or plate with a robot link of friction 1 keep 1 (larger-value rule).
- Remaining doubt, from the case: robosuite names no material; wood is inferred from the textures.

## interactions
No earlier approved fixes, so `current.diff` equals `fix.diff`. `$RUN --seed 3 --no-log --base pjl/fixes/peg_insertion-F01/current.diff` gives the same state hash as the run with `--diff fix.diff` (7da4a090bdd3c610...).

## video
`evidence/key.mp4` (0.46 MB), made with this fix, same camera, seed and window as the case's:
`$VIDEO pjl/fixes/peg_insertion-F01/runs/as_is pjl/fixes/peg_insertion-F01/runs/fixed --out pjl/fixes/peg_insertion-F01/evidence/key.mp4 --cam close --t0 2.8 --t1 4.6 --slow 4 --labels "as is" "with the fix"`

## balance
Five constants on two parts; no knob, flag, gate or code path. Both parts must change, because the larger value wins. Generality given up: other wood-textured objects keep friction 1, and a `CylinderObject` that a user builds and presses on this plate still gives 1. A texture-to-friction rule would cover them, at the price of changing grasps and tying physics to appearance.

## pr_text
Fix friction of the wooden peg and plate in TwoArmPegInHole

**What this changes**
- `two_arm_peg_in_hole.py`: the peg gets sliding friction 0.5 instead of the `CylinderObject` default of 1.
- `plate-with-hole.xml`: the four plate boxes get sliding friction 0.5 instead of MuJoCo's default of 1.

Torsional and rolling friction are unchanged, and so is the `CylinderObject` default.

**Why**

Both parts are textured as wood, but neither had a friction chosen for it. Clean dry wood on wood is about 0.25 to 0.5 ([Engineering ToolBox](https://www.engineeringtoolbox.com/friction-coefficients-d_778.html)); 0.5 is the upper end. With 1, a peg pressed on the plate beside the hole can stick there. In one run it was held by a friction force of 0.74 times the normal force, which dry wood could not supply. Both parts have to change because MuJoCo uses the larger friction of the two geoms.

**Effect**

I used a scripted controller that presses the peg on the plate and slides it to the hole, with two Pandas and with two Sawyers, 10 seeds each (0-9):

| | friction 1 | friction 0.5 |
|---|---|---|
| peg goes through the hole | 4 of 20 | 20 of 20 |
| `_check_success()` at the end | 15 of 20 | 20 of 20 |

On 10 further seeds each (10-19) the effect is smaller: the peg goes through the hole in 14 of 20 runs with friction 1 and in 20 of 20 with 0.5.

- In the 37 other environment and robot combinations I ran, trajectories under seeded random actions are bit-identical.
- The outcome of `python -m pytest` is the same with and without the change. In my setup, 6 tests fail and 2 files do not import either way; the causes are missing offscreen rendering and the missing `mink` and `h5py` packages.

**Please note**
- `TwoArmPegInHole` results that involve contact between peg and plate will differ from earlier versions.
- The docs do not name a material; I inferred wood from the textures. If another material was intended, the value should be different.
- The wood-textured cubes in `Stack` and `TwoArmTransport` also have friction 1. I left them alone because their friction also affects how grippers hold them.

To check the values:
```python
import robosuite as suite

env = suite.make("TwoArmPegInHole", robots=["Panda", "Panda"], has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
for name in ("peg_g0", "hole_g0", "hole_g1", "hole_g2", "hole_g3"):
    print(name, env.sim.model.geom_friction[env.sim.model.geom_name2id(name)])
```

