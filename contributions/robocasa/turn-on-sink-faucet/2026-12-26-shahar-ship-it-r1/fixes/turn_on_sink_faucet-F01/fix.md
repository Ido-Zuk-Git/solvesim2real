# Fix turn_on_sink_faucet-F01

## case
turn_on_sink_faucet-R01. Kept parts:
- P1: `armature="2"` adds 2 kg m2 to a lever whose own inertia is 3.0e-5 kg m2.
- P2: `frictionloss="1"` is 2.5 to 5 times the operating torque of real cartridges.
- P3: `damping="0.5"` alone exceeds the whole real operating torque above 0.8 rad/s.

BASE yes: the values of `demo.diff` are kept; they are moved from robosuite to RoboCasa's `Sink` class, where they cover every sink. All 84 scene runs of the fix branch have the same state hash as the case's runs of `demo.diff` (`evidence/seeds.json`).

## level
The cause is stored model data: the two lever joints in all 50 sink `model.xml` files of RoboCasa. These files come from RoboCasa's asset download and are git-ignored (`.gitignore:151`); the code that loads them, `robocasa/models/fixtures/sink.py`, is in git. The fix goes to **RoboCasa's model defaults, set by its loader**.
- engine (MuJoCo): not chosen. It simulates the stored values as documented: armature is an added inertia "usually due to a rotor", friction loss is a soft constraint (case source S3).
- simulator core (robosuite): not chosen. It holds no faucet values; a special case for one benchmark's joint names does not belong there. `fix.diff` does exactly this, as a stand-in for measurement only.
- model defaults, in the asset files: the most direct place, but not reachable by a pull request, since the files are not in the repository. If the maintainers correct the asset package, the block in `sink.py` can be deleted.
- model defaults, in the loader (**chosen**): `Sink.__init__` sets the values when the model is loaded, so existing downloads are corrected without a new download. RoboCasa's `Fixture` classes already edit the loaded XML in the same way (scale, positions, region colours).
- special case (per kitchen, task or sink model): not needed; all 50 models carry the same values.

## patch
Branch `pjl/turn_on_sink_faucet-F01` in **`pjl/fixes/runs/robocasa`** (a RoboCasa clone, not the usual `pjl/fixes/runs/upstream`), commit 3a041b876aedcd16eee97942c3914d0201427950, based on the pinned RoboCasa commit 8471065f52d088a0070d310c0d6ed599d099089e. The commit author is the placeholder `pjl <pjl@localhost>`: set the real author before sending (`git commit --amend --reset-author`).
```diff
diff --git a/robocasa/models/fixtures/sink.py b/robocasa/models/fixtures/sink.py
index 413bc73..f936099 100644
--- a/robocasa/models/fixtures/sink.py
+++ b/robocasa/models/fixtures/sink.py
@@ -13,6 +13,21 @@ from robosuite.utils.mjcf_utils import (
 )
 
 
+# Dynamics of a single-lever faucet handle, applied to both of its joints. They replace
+# the values stored in the downloaded sink models (armature 2, frictionloss 1, damping 0.5).
+HANDLE_JOINT_DYNAMICS = dict(
+    # kg m^2, about the inertia of a metal lever (the model's lever weighs only grams)
+    armature="0.0005",
+    # N m, data sheets of 35 mm faucet cartridges give 0.15 to 0.40
+    frictionloss="0.3",
+    # N m s/rad, an estimate: no published value. Keeps friction plus damping within
+    # 0.40 N m up to 2 rad/s (fully open in a quarter of a second)
+    damping="0.05",
+    # firm dry friction: with MuJoCo's default the lever slowly sinks under its own weight
+    solimpfriction="0.9999 0.9999",
+)
+
+
 class Sink(Fixture):
     """
     Sink fixture class. The sink has a handle_joint that can be turned on and off to simulate water flow
@@ -32,6 +47,15 @@ class Sink(Fixture):
             xml=xml, name=name, duplicate_collision_geoms=False, *args, **kwargs
         )
 
+        handle_joint_names = [
+            f"{self.naming_prefix}{joint}"
+            for joint in ("handle_joint", "handle_temp_joint")
+        ]
+        for joint in self.worldbody.iter("joint"):
+            if joint.get("name") in handle_joint_names:
+                for attribute, value in HANDLE_JOINT_DYNAMICS.items():
+                    joint.set(attribute, value)
+
     def get_reset_region_names(self):
         return ("basin", "basin_right", "basin_left")
```
`fix.diff` and `current.diff` hold a **stand-in for measurement, not to be sent**: the same four values set in robosuite's `_initialize_sim`, because `$RUN --diff` can only patch robosuite. The stand-in is also on the local branch `standin/turn_on_sink_faucet-F01-DO-NOT-SEND` in `pjl/fixes/runs/upstream`, only so that `suite.py` can test it. One difference: the stand-in also changes models restored from a saved XML string (dataset playback); the real fix does not.

**Running the real branch with the workspace tools:** `PJL_VERSION=pjl/fixes/turn_on_sink_faucet-F01/version_fixed.json` in front of `run.py` or `pyrun.py` (with `--base none`) imports RoboCasa from the branch. The clone's git-ignored assets are symlinks into `sim/robocasa` (`link_assets.py`).

## upstream_status
On 2026-12-27 both upstream heads are the pinned commits (`$UPSTREAM`: robosuite 5ce6643f, RoboCasa 8471065f), so nothing has changed. GitHub search of RoboCasa issues and pull requests: "armature" 0 results, "frictionloss" 0; "faucet", "sink" and "damping" gave none about the lever's values, judged by title.

## tests
**RoboCasa** has no test runner; its `tests/` are mostly command-line scripts, and `test_env_determinism.py` is the only unittest file. No test is added: upstream does not test fixture values, and `sinks.py` covers all 50 sinks.
- That test as shipped, one call per environment (`determinism.py`, 372 calls per side; `evidence/determinism_branch.jsonl`, `determinism_as_is.jsonl`): 0 of 372 pass on either side, with the same error for every call. **It is broken upstream and says nothing about the fix**: its mock of `numpy.random.uniform` ends up in a colour attribute (350 calls) or gives invalid probabilities (17), three calls hit a class that needs an extra argument, and two need a texture pack that is not downloaded here.
- The same test body without the mocks, in the ten target kitchens (`determinism.py --no-mocks`), on the fix branch: all 30 tasks that use the faucet handle pass (`evidence/determinism_handle_branch.jsonl`). AfterwashSorting is on the test's own skip list.
```bash
P="python3 sim/tools/pyrun.py --base none"; F=pjl/fixes/turn_on_sink_faucet-F01
PJL_VERSION=$F/version_fixed.json $P $F/determinism.py OUT.jsonl 0 12          # as shipped, part 0 of 12
PJL_VERSION=$F/version_fixed.json $P $F/determinism.py --no-mocks OUT2.jsonl 0 1 $(cat $F/evidence/handle_envs.txt)
```
- Not run: `test_fixtures.py`, `test_door_fixtures.py`, `test_layouts.py`, `test_tasks_validity.py`, `test_novel_instruction.py`, `test_datasets.py`, `test_dataset_playback.py`, `test_env_speed.py`, `test_asset_load_speed.py`. They are command-line scripts, and I did not try them.
- Style: `black` 22.10.0, the version in RoboCasa's `.pre-commit-config.yaml`: the file is unchanged by it.

**robosuite**, for the stand-in only: `python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev standin/turn_on_sink_faucet-F01-DO-NOT-SEND --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY`: 260 passed, 61 skipped, 1 failed on both sides; no test changed. The failure on both sides is `tests/test_controllers/test_composite_controllers.py::test_basic_controller_predefined_robots[None-GR1FixedLowerBody]`.

## generality
**Where it occurs.** I read every fixture XML file of RoboCasa. The combination armature 2, friction loss 1, damping 0.5 is on 100 joints: `handle_joint` and `handle_temp_joint` of all 50 sink models, and on no other joint. All sinks are loaded by the one class `Sink`.

**Condition.** The joint belongs to a `Sink` and is named `handle_joint` or `handle_temp_joint`. The spout joint and every other fixture keep their values.

**All 50 sinks**, each loaded by its own class, without robot or kitchen (`sinks.py`; `evidence/sinks_as_is.json`, `sinks_fixed.json`):

| lever, constant torque on the hinge | as is | fixed |
|---|---|---|
| opens (0.40 rad) at 0.15 N m within 2 s | 0 of 50 | 0 of 50 |
| at 0.40 N m, the top of the data-sheet range | 0 of 50 | 50 of 50, in 0.19 to 0.21 s |
| at 0.90 N m | 0 of 50 | 50 of 50, in 0.044 to 0.046 s |
| keeps turning after release at 0.2 rad/s | 0.38 s | 0.05 s |
| sinks by itself in 10 s, largest of 50 | 0.00006 rad | 0.00017 rad |

**Where the condition is false** (robosuite Lift and Door, seeds 0 and 3, 100 control steps): bit-identical. These have no RoboCasa code, so this tests the stand-in.

**Kitchens where nobody touches the lever** (TurnOffSinkFaucet, TurnSinkSpout, AdjustWaterTemperature, PickPlaceCounterToSink, RinseSinkBasin, TurnOnStove, OpenDrawer; seeds 0 and 3, random arm commands). The condition is true here, because every one of these kitchens has a sink, so runs are not bit-identical: the solver handles all joints together. The largest difference in any other joint coordinate is 2.4e-3 (a loose object on a counter); the robot's is at most 1.2e-3. No solver warnings on either side (`evidence/envs.json`).

**Not covered.**
- Other robots: GR1FixedLowerBody and Tiago do not run in this environment even without the fix (a missing controller package or joint; a solver error), so only PandaOmron was tested in kitchens. The fix does not depend on the robot.
- Other fixtures: 413 joints of stoves, ovens, toasters, toaster ovens and microwaves (mostly knobs) carry armature 0.5 or 1 with friction 0.75, and dishwasher and oven doors armature 1. They look like the same kind of placeholder, but need their own sources and case, so they are left alone.

## cost
`bash pjl/fixes/turn_on_sink_faucet-F01/cost.sh OUTDIR` (runs `cost.py`; `scene` times the stand-in, `scene_branch` and the other kitchens time the real branch, Lift and Door the stand-in):

pass: run time -2.0 % (98 % interval -5.7 to +0.3 %, limit 5 %) over 9 environments, 54 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 7.26 | 7.49 | -3.6 % | 2102 | 2047 |
| scene_branch | 3 | 7.03 | 7.51 | -3.7 % | 2086 | 2082 |
| TurnOffSinkFaucet | 3 | 6.34 | 6.09 | -5.4 % | 2107 | 2106 |
| AdjustWaterTemperature | 3 | 5.27 | 4.91 | -2.0 % | 1624 | 2076 |
| RinseSinkBasin | 3 | 5.28 | 5.06 | -4.3 % | 1988 | 2062 |
| OpenDrawer | 3 | 5.79 | 6.02 | +0.3 % | 2012 | 2253 |
| TurnOnStove | 3 | 5.22 | 5.64 | -7.5 % | 1914 | 1899 |
| Lift | 3 | 1.83 | 1.73 | -6.4 % | 959 | 940 |
| Door | 3 | 1.66 | 1.66 | -0.2 % | 862 | 860 |

Nothing stayed `open`. Memory: the model has the same size; only four numbers per joint differ. The peaks scatter by several hundred MB from run to run on this Mac, on both sides: AdjustWaterTemperature reads higher with the fix (1895 to 2103 MB against 1554 to 2048), TurnOnStove lower (1447 to 2138 against 1800 to 2136). With 3 pairs per environment this shows no clear difference, not an exact zero.

## correctness
**Key measurement**, seed 12 (`evidence/lever.json`, from the real branch): as is the lever stops at 0.370 rad and no water runs. Fixed it passes 0.40 rad 0.39 s after it starts to move, with at most 0.48 N m from the hand, and the episode succeeds.

**All 84 episodes** (seeds 0-53, spawn 0-29, real branch; `seeds.py`, `compare_seeds.py`): 71 succeed as is, 81 fixed. 11 turn from failure to success, 1 from success to failure, 2 fail on both sides. This is a check of the final fix, not a new flip test: the case and the Judge already used these seeds.

**The one new failure**, seed 0: the hand first hits the lever with 79 N and swings it 0.41 rad sideways. The later push then slides off at 0.338 rad (`lever_path.py`). A real lever can be knocked aside like this, since sideways turning also takes only 0.15 to 0.40 N m [S1]; the heavy lever hid it.

**Each value:**
- `frictionloss` 0.3 N m: inside both data-sheet ranges (0.15 to 0.40 N m; 0.20 and 0.25 N m, +0.1/-0.075) [S1, S2 of the case].
- `armature` 0.0005 kg m2: near a metal lever's inertia. The simulated shape in solid steel gives 1.9e-4 to 3.6e-4 kg m2 and a deliberately heavy rod 0.00375 (case). The model's own lever has only 3e-7 to 1e-4. With 0 instead, the 8 seeds tested end the same way, so this value is for realism and does not decide results.
- `damping` 0.05 N m s/rad: **an estimate; no published value was found.** It is bounded by the data sheets: their torque is the whole resistance, so friction 0.3 plus damping should stay within 0.40 N m at the speed of a hand. That gives 0.10 N m at 2 rad/s, or 0.05 (2 rad/s opens the full 0.5 rad in 0.25 s; the fastest speed in seed 12 is 1.66 rad/s). The 2 rad/s is my assumption, since the sheets give no test speed. The result hardly depends on it: over the 13 as-is failures and seed 0, damping 0, 0.05 and 0.1 give 11, 11 and 12 successes, and only seed 0 changes (`evidence/damping.json`).
- `solimpfriction` 0.9999: needed. MuJoCo's dry friction is soft by default, and a light lever then creeps under its own weight: up to 0.18 rad in 10 s untouched, more than 0.05 rad in 10 of 50 sinks (`evidence/sinks_soft_friction.json`). Seeds 0 and 10 then end in success, which may be the sagging rather than the push.

**Evidence against the case, found here.** A test-bench maker writes that EN 817 allows an operating torque of up to 3 N m after the endurance test ([LF Technologies](https://www.lf-technologies.com/hydraulic-test-benches/blog/how-long-does-the-mechanical-endurance-testing-of-valves-according-to-the-EN-standard-last); I did not see the standard itself). So a 1 N m lever would not break the standard. That is a limit for a worn tap, not a typical value: the data sheets give 0.15 to 0.40 N m, and one shows 0.2 to 0.3 N m over 350 000 cycles (Judge, S2). It says nothing for an armature of 2.

**Side effects:**
- Energy: hand work 0.111 J against 0.113 J of friction and damping loss plus 0.0007 J of motion.
- Time step: the case's test at 0.5 ms (seeds 0, 12, 17) used the same values and gives the same results as 2 ms.
- Recorded demonstrations: playback restores the model XML stored with each episode, so it keeps the old values. **New rollouts do not: policies trained on existing data will meet a lighter lever.** Among the 70 episodes that succeed on both sides, the water comes on 5 to 69 control steps earlier (median 24.5, about 1.2 s).

## interactions
No earlier approved fixes (`base.diff` is empty). This case's key measurement with `--base pjl/fixes/turn_on_sink_faucet-F01/current.diff` (seed 12): success, largest angle 0.419 rad, state hash 6f6a17214bf3..., the same as the real branch and as `demo.diff`.

## video
- `evidence/key.mp4`: seed 12, camera `top`, from 12.1 s at half speed, as is | fixed; the same view and window as the case's clip. The fixed side is the real RoboCasa branch.
```bash
F=pjl/fixes/turn_on_sink_faucet-F01; C=pjl/cases/turn_on_sink_faucet-R01
python3 sim/tools/run.py --seed 12 --base $C/base.diff --out $C/runs/as_is
PJL_VERSION=$F/version_fixed.json python3 sim/tools/run.py --base none --seed 12 --out $F/runs/s12_branch
bash $F/key_clip.sh $F/evidence/key.mp4 $C/runs/as_is $F/runs/s12_branch $F/runs/clip top
```

## balance
One table of four values and one loop, for all sinks. No option, flag or per-model case. Traded away:
- The values are the same for every faucet, though real ones differ; the data sheets do not support a finer split.
- The loader overrides the XML, so editing these attributes in a sink's `model.xml` has no effect. The comment in the code says so.
- The knobs with similar values are not touched (see generality).

Each value is needed or justified above; armature and damping could be 0 without changing the tested results, but the as-is values must be replaced by something, and these are closer to a real lever.

## pr_text
Sink: realistic joint dynamics for the faucet handle

**Problem.** All 50 downloaded sink models give both faucet handle joints (`handle_joint`, `handle_temp_joint`) `armature="2" frictionloss="1" damping="0.5"`.

- Armature 2 kg m² is over 500 times the inertia of a heavy real lever (0.5 kg, 15 cm: 0.004 kg m²).
- Friction of 1 N m is 2.5 times the highest operating torque on the data sheets of two 35 mm faucet cartridges: [0.15 to 0.40 N m](https://papasalada.net/images/pdf/en35s.pdf) and [0.20 to 0.25 N m](https://pim.genebre.es/genebre/documents/fichas_tecnicas/100053.pdf).

A push that opens a real faucet does not move the simulated one, and the handle keeps turning after it is released.

**Change.** `Sink` sets the joint values when it loads the model. The model files come with the asset download, so they cannot be changed in this repository; if you prefer to correct the assets, this block is not needed.

| | before | after | basis |
|---|---|---|---|
| `frictionloss` (N m) | 1 | 0.3 | data sheets above |
| `armature` (kg m²) | 2 | 0.0005 | about the inertia of a metal lever |
| `damping` (N m s/rad) | 0.5 | 0.05 | estimate: friction plus damping stays within 0.40 N m up to 2 rad/s |
| `solimpfriction` | default | 0.9999 0.9999 | without it the light handle slowly sinks under its own weight |

**Effect** (MuJoCo 3.3.1, PandaOmron)

- All 50 sinks: a constant 0.4 N m now opens the handle in about 0.2 s. Before, 0.9 N m did not open any of them.
- `TurnOnSinkFaucet`, 84 episodes with a controller that follows your published human demonstrations: 71 succeeded before, 81 after. One episode now fails, because the hand knocks the handle sideways first.
- Run time: no measurable increase.

**Please note**

- Results on tasks that use the faucet will change, and policies trained on existing demonstrations will meet a lighter handle. Playback of recorded episodes should not change, because it restores the model stored with each episode (read in the code, not run).
- The damping is an estimate; I found no published value.
- Stove, oven and toaster knobs have similar values (armature 1, friction 0.75). This PR does not change them.

