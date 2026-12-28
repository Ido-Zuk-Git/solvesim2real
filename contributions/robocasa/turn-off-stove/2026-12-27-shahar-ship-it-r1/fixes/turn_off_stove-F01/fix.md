# Fix turn_off_stove-F01

## case
turn_off_stove-R01. Kept parts, all covered by this one fix:
- P1 sliding friction 100 on every stove knob
- P2 knob joint armature 1 kg m2 (stoves), 0.01 (stovetops)
- P4 torsional 0.5 and rolling 0.01 friction on the same geoms

BASE no: "(the human's reason, not published)". `demo.diff` was not used as a base. Looking for what could be wrong with it gave a real defect: lowering the armature to 0.0005 also removed the knob's dry friction. Its knob starts to turn at 0.047 N m although its `frictionloss` is 0.75 N m, and at half the friction torque, where a real knob stands still, it turns at 40 deg/s (`evidence/joint.json`; 37 to 43 deg/s on all 49 stove models, `evidence/knobs.txt`, `hold_deg_s`). The new approach:

| | demo.diff | this fix |
|---|---|---|
| contact friction | 0.8 forced by `priority`, which overrides the gripper and needs `condim` and `solref` copied from the pads | the 100 is removed; the gripper's own friction counts, contact type and softness stay as they were |
| armature | 0.0005 | 0.001, the value RoboCasa's other knobs already have |
| dry friction | lost (0.047 instead of 0.75 N m) | kept (0.755 N m) |
| where | stoves only | every fixture with a knob |

What the human should know before judging the video: `key.mp4` still shows the hand slipping off, and it must. The recorded motion pulls the knob outward with 275 N, which works only on a glued knob. That the fixed knob can be turned is shown by `evidence/good_grip.mp4` (section correctness).

## level
Cause: placeholder values in RoboCasa's downloaded models, which nothing in the loading code corrects.
- engine | make MuJoCo combine friction differently, or make dry friction independent of inertia | not chosen: both are documented behaviour, not bugs. The larger coefficient wins at equal priority ([Modeling, Contact parameters](https://mujoco.readthedocs.io/en/3.3.1/modeling.html)); constraint softness is R = (1-d)/d x inverse inertia ([Computation](https://mujoco.readthedocs.io/en/3.3.1/computation/index.html)). No engine build was tried for this reason.
- simulator core, robosuite | give the gripper pads a higher priority | not chosen: it would change every grasp of every object, and it would leave the wrong value and the inertia in place.
- simulator core, RoboCasa `Fixture` | correct the knobs where every fixture model is loaded | chosen: one place covers all fixture classes, takes effect without any setting, and touches nothing but knobs.
- model defaults, the 50 stove files and the other `model.xml` | correct the numbers in the files | the cause is there, but the files are a download and git-ignored, so no pull request can change them. The PR text offers this to the maintainers as the alternative.
- special case, `Stove.__init__` | as in the demo | not chosen: ovens, microwaves, toaster ovens and toasters have the same values (section generality).

This is a parameter fix. It is automatic, changes no global default, and applies under one condition: the joint's name contains "knob".

## patch
Branch `pjl/turn_off_stove-F01` in `pjl/fixes/runs/robocasa` (a clone of RoboCasa, not robosuite: the fix changes only RoboCasa, so the pull request goes to https://github.com/robocasa/robocasa, branch `main`), commit 9b95d9b3cae2b85fee87a1e5be2cefe0e5eef47d, based on the pinned commit 8471065f52d088a0070d310c0d6ed599d099089e. `pjl/fixes/runs/upstream` was not made. The commit has a placeholder author ("PJL Corrector"); set your own before sending.
```diff
diff --git a/robocasa/models/fixtures/fixture.py b/robocasa/models/fixtures/fixture.py
index 75b1dc8..57e83af 100644
--- a/robocasa/models/fixtures/fixture.py
+++ b/robocasa/models/fixtures/fixture.py
@@ -115,6 +115,7 @@ class Fixture(MujocoXMLObjectRobocasa):
             duplicate_collision_geoms=duplicate_collision_geoms,
             scale=scale,
         )
+        self._set_knob_physics()
         if pos is not None:
             self.set_pos(pos)
 
@@ -236,6 +237,25 @@ class Fixture(MujocoXMLObjectRobocasa):
     def _add_init_elements(self):
         pass
 
+    def _set_knob_physics(self):
+        """
+        Gives every knob a realistic contact friction and inertia. Many of the downloaded
+        models have a friction coefficient of 100 and an armature of up to 1 kg m^2 there.
+        """
+        for body in self.worldbody.iter("body"):
+            for joint in body.findall("joint"):
+                joint_name = joint.get("name", "")[len(self.naming_prefix) :]
+                if "knob" not in joint_name.lower():
+                    continue
+                # same as the knobs of the blenders and stand mixers
+                joint.set("armature", "0.001")
+                # MuJoCo's dry friction is soft in proportion to 1 / inertia: with the default,
+                # a light knob creeps under torques far below its frictionloss
+                joint.set("solimpfriction", "0.9999 0.9999")
+                # use MuJoCo's default, so that the friction of the gripper counts
+                for geom in body.findall("geom"):
+                    geom.attrib.pop("friction", None)
+
     def set_origin(self, origin):
         """
         Set the origin of the fixture to a specified position
```
`fix.diff` is this patch on the composite; `current.diff` is identical because `base.diff` is empty.

## upstream_status
RoboCasa `main` is at 8471065f52d088a0070d310c0d6ed599d099089e and robosuite `master` at 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (`git ls-remote`, 2026-12-28): both are still the pinned commits. Issues and pull requests of robocasa/robocasa searched for knob, friction, armature, stove: only [PR 250](https://github.com/robocasa/robocasa/pull/250) (open) is related. It corrects the sink's faucet handle in `sink.py`, uses the same `solimpfriction`, and says that stove, oven and toaster knobs are not changed. No line is shared: its joints are named `handle_joint` and `handle_temp_joint`. No CONTRIBUTING file; the style tool is `black` 22.10.0 (`.pre-commit-config.yaml`).

## tests
`bash pjl/fixes/turn_off_stove-F01/evidence/suite.sh 8471065f52d088a0070d310c0d6ed599d099089e pjl/turn_off_stove-F01` (it links the downloaded assets into the checkouts, then calls `pjl/suite.py --against`): before 3 passed, 3 failed, 1 error; after 3 passed, 3 failed, 1 error; `"changed": []`.

The failures are the same on both sides and do not come from the fix, but these four tests therefore say nothing about it: `test_env_speed.py` needs the module `tianshou`; `test_dataset_playback.py` gets no dataset path; `test_novel_instruction.py` stops with `KeyError: 'composite'`; `test_env_determinism` stops with "attribute 'rgba' does not have enough data". `test_fixtures.py` and `test_door_fixtures.py` are interactive scripts without a pytest test.

`black --check` (22.10.0): file unchanged. No test was added: upstream has no test of a fixture's physical values.

## generality
Where the situation occurs (`python3 evidence/survey.py sim/robocasa/robocasa/models/assets OUT.md`, 2611 model files, `evidence/survey.md`): friction "100 0.5 0.01" is on 1073 collision geoms, all of them on knobs, in stoves, stovetops, ovens, microwaves, toaster ovens and toasters; only 586 are in the stove files the case names. An armature above 0.001 is on 527 knob joints. Blenders, stand mixers and a few ovens and toasters have knobs with MuJoCo's default friction and armature 0.001: the fix gives the others these values.

Every fixture model with a knob that has a grip bar, 232 models, with robosuite's Panda hand alone (`bash evidence/knobs.sh OUT NAME=EXPORT ...`, `evidence/knobs.txt`). Median (range):

| 49 stoves and stovetops | as is | demo.diff | fix |
|---|---|---|---|
| largest outward pull before the hand slips, stoves (N) | 1788 (570 to 2463) | 18.7 (14 to 26) | 61.7 (16 to 82) |
| the same, stovetops (N) | 1407 (200 to 2920) | 15.8 (5 to 134) | 54.0 (5 to 323) |
| turning rate at half the friction torque, stoves (deg/s; real: 0) | 0.023 | 40.4 | 0.021 |
| the same, stovetops (deg/s) | 2.96 | 42.4 | 0.029 |
| knob follows a hand turned by 60 deg, stoves (deg) | 40.3 (30 to 49) | 51.6 (42 to 56) | 38.0 (28 to 49) |
| the same, stovetops (deg) | 33.4 (-9 to 56) | 42.5 (9 to 59) | 29.4 (-14 to 55) |

The other appliances behave the same way (table in `evidence/knobs.txt`). Two 20 N fingers at the pads' coefficient of 2 give 80 N; some models exceed that (at most 323 N, Stovetop015). There the pull is still all friction (at most 0.1 N without friction, `evidence/leftovers.json`), so the hand must press harder than its 20 N finger limit in that position; I did not trace how.

Where the condition is false: `bash evidence/envs.sh OUT WITHOUT_EXPORT WITH_EXPORT TABLE.md`, 12 environments (`evidence/envs.md`).
- Without a knob (robosuite's Lift and Door): bit-identical.
- Kitchens: every one tried has 7 to 12 knobs, so none is bit-identical. Only values of knobs differ in the compiled models (0 others in all 12). With no contact on a knob, the other joints differ by at most 1.1e-3 (m or rad) within 5 s of random motion, no knob moves differently, and there are no solver warnings.

## cost
`bash pjl/fixes/turn_off_stove-F01/evidence/cost.sh OUT fix.diff WITHOUT_EXPORT WITH_EXPORT` (runs `pjl/cost.py`):

pass: run time +1.3 % (98 % interval +0.4 to +3.9 %, limit 5 %) over 5 environments, 120 runs; open: scene

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 40 | 7.21 | 7.56 | +3.9 % | 2478 | 2496 |
| Lift | 5 | 0.89 | 0.90 | +0.9 % | 938 | 989 |
| OpenDrawer | 5 | 4.58 | 4.64 | +1.2 % | 2173 | 2171 |
| TurnOnToasterOven | 5 | 3.92 | 3.94 | +0.4 % | 2158 | 2180 |
| TurnOnBlender | 5 | 4.39 | 4.32 | +0.3 % | 2235 | 2247 |

`open`: the scene alone. Its median is +3.9 %, below the limit, but after 40 pairs its interval still reaches above 5 %. Part of the difference is longer episodes, because an episode ends when the burner goes off (`python3 evidence/cost_steps.py OUT`, `evidence/cost_steps.txt`): in the 20 pairs of equal length it is +1.8 %, and per simulated second, over all 40 pairs, +0.7 %.

Peak memory: the differences (-2 to +51 MB) are noise. The largest is in Lift, whose runs are bit-identical.

The bug occurs in the scene, OpenDrawer, TurnOnToasterOven and TurnOnBlender (every kitchen has such knobs) and not in Lift. The patch runs once per fixture when a kitchen is loaded and adds nothing per step.

## correctness
**Key measurement** (pretrain seed 8; `evidence/grip.py`, `slip.py` and `compare.py` of the case on the logged run; `evidence/grip_fix.json`, `slip_fix.json`, `compare_fix.json`):

| | as is | fix |
|---|---|---|
| friction / normal force, largest | 100 | 2.0 |
| the same, median | 20.5 | 1.0 |
| friction coefficients of the knob's contacts | 100 | 1 (finger) and 2 (pad) |
| contact type and softness | condim 3, 4; solref 0.015 0.75, 0.02 1 | the same |
| knob at the end | 17.9 deg, off | 70.4 deg, on |

**Joint alone** (`$PY evidence/joint.py OUT.json`): a stove knob released at 52.8 deg/s coasts 31.2 deg as is and 0.5 deg with the fix; it starts to turn at 0.927 N m as is and at 0.755 N m with the fix (`frictionloss` 0.75).

**Results on the recorded demonstrations** (`bash evidence/results.sh OUT fix.diff`, all 90 seeds, `evidence/results.md`): 83 succeed as is, 37 with the fix; 46 success to failure, 0 the other way. The demo correction changed 31 (29 and 2). The fix changes more because its knob keeps its 0.75 or 1 N m of friction, which the demo had removed by accident. In the case's own tests a harmless 5 % change flipped 0 of 60.

**Can the fixed knob be turned?** The recordings were made on glued knobs, so they cannot answer this. `bash evidence/good_grip.sh OUT NAME=EXPORT ...` uses the same kitchens, robot, start and success test, but near the knob the arm grips the bar squarely and re-grips if needed. 20 kitchens (target 0-9, pretrain 0-9), `evidence/good_grip.txt`:

| | as is | fix |
|---|---|---|
| square grip | 16 of 20 | 13 of 20 |
| recorded motions, same seeds | 17 of 20 | 10 of 20 |

So a proper grip loses 3 of 20 instead of 7. Of the 7 failures with the fix, 3 (pretrain 5, 7, 8) never bring the hand closer than 14 mm to its goal; the other 4 grip and slip before the end. The controller is simple and was written for this check; 13 of 20 is not a limit of the knob.

**Side effects, stated plainly**
- 9 of the 169 affected models (2 ovens, 4 toaster ovens, 3 toasters) could be turned by at least 10 deg as is and no longer can (`evidence/leftovers.json`). They are small dials whose `frictionloss` of 0.75 N m is more than this hand can pass on without glue; with 0.1 N m, the value of RoboCasa's other toaster knobs, all 9 turn 38 to 57 deg. The fix leaves `frictionloss` alone because the case dropped it (P3) for lack of a source.
- The pads' coefficient of 2 is above the best measured pad (1.71 at 12.5 N, S2 of the case). It is robosuite's value for every object, not part of this bug.
- 0.001 kg m2 is above a real knob's inertia (0.00002 to 0.00014, the case's estimate); it no longer matters, since the coast is 0.5 deg.

## interactions
No fix was approved before (`pjl/history.md (not included)` is empty), so there is nothing to conflict with. The key run on the case's base with `fix.diff`, and on `current.diff` (`evidence/interactions.txt`):
```
--base pjl/cases/turn_off_stove-R01/base.diff --diff pjl/fixes/turn_off_stove-F01/fix.diff kitchen-a880402e7780-pinned-dd08cb493fcbbf66 a0f542a83cee4cef5213d69321119ea2674b4f9202359cc78d7dd0ce68ce8f7a 0 70.44788781698854
--base pjl/fixes/turn_off_stove-F01/current.diff kitchen-a880402e7780-dd08cb493fcbbf66-nodiff a0f542a83cee4cef5213d69321119ea2674b4f9202359cc78d7dd0ce68ce8f7a 0 70.44788781698854
```

## video
- `evidence/key.mp4`: as is | fixed, pretrain seed 8, camera side, 10.2 to 11.72 s, 4x slower: same as the case's.
- `evidence/good_grip.mp4`: the fixed knob turned to off by a square grip, target seed 0, camera side, 11 to 15.7 s, 2x slower.

Both: `bash evidence/videos.sh AS_IS_RUN FIXED_RUN GOOD_GRIP_LOG OUTDIR`, with
`$RUN --variant pretrain --seed 8 --base <casedir>/base.diff [--diff fix.diff] --out ...` and
`$PY evidence/good_grip.py EXPORT OUT.json target:0 --log DIR`.

## balance
20 added lines in one file: one method and its call. No knob, flag or option.
- The name condition is needed: without it doors, drawers and handles would change too.
- `solimpfriction` is needed: without it a knob at half its friction torque turns at 21 deg/s on stoves and 25 on stovetops (`nosolimp` in `evidence/knobs.txt`; `evidence/nosolimp.diff`).
- `armature` is needed: without it a released stove knob coasts 31 deg.
- Traded for simplicity: one friction and one inertia for all knobs instead of values per model, and `frictionloss` untouched, with the 9 small dials above as the price.
- Traded for generality: 23 blender and toaster knobs that already had realistic friction and inertia also get the firmer dry friction, which stops their creep (2.9 to 0.003 deg/s at half the friction torque).

## pr_text
Fixtures: realistic contact friction and inertia for knobs

**Problem.** Most knobs in the downloaded fixture models have placeholder physics:

- Friction 100 (`friction="100 0.5 0.01"`) on all knob collision geoms of the stoves and stovetops, and on most of those of the ovens, microwaves, toaster ovens and toasters. MuJoCo uses the larger value of the two geoms, so this overrides any gripper. Rubber and silicone reach about 0.3 to 1.7 ([rubber on steel](https://www.gortef.com.au/resources/tools/coefficient-of-friction-chart), [silicone finger pads](https://www.eng.yale.edu/grablab/pubs/Leddy_RAL2020.pdf)). In one `TurnOffStove` episode, two fingers that press with 1.4 N and 21 N pull the knob outward with 275 N and do not slip.
- Armature 1 kg m² on the stove knobs, the inertia of a 50 kg disc 40 cm wide. A knob released at 53°/s turns another 31° by itself, more than the 20° within which a burner counts as off.

**Change.** `Fixture` corrects every joint with "knob" in its name when it loads the model. The model files come with the asset download, so they cannot be changed in this repository; if you prefer to correct the assets, this method is not needed.

| | before | after | basis |
|---|---|---|---|
| `friction` | 100 0.5 0.01 | not set (MuJoCo's default 1 0.005 0.0001) | as on your blender and stand mixer knobs; the gripper's friction now counts |
| `armature` (kg m²) | 1, 0.5 or 0.01 | 0.001 | as on your blender and stand mixer knobs |
| `solimpfriction` | default | 0.9999 0.9999 | without it the light knob creeps at half of its `frictionloss` |

**Effect** (MuJoCo 3.3.1, Panda gripper)

- 49 of the 50 stove and stovetop models, gripper alone: the pull at which the hand slips off falls from a median of 1788 N to 62 N (stoves) and from 1407 N to 54 N (stovetops). On stoves, a square grip still turns the knob about as far as before (median 38° instead of 40° for a 60° turn of the hand; stovetops 29° instead of 33°).
- Only knobs change: in 12 environments, no other value of the compiled model differs. `Lift` and `Door`, which have no knob, give bit-identical runs.
- Run time: +1.3 % (median over `TurnOffStove` and four other environments); the change adds nothing per step.

**Please note**

- **Results on knob tasks will change.** With a controller that follows your published `TurnOffStove` demonstrations, 83 of 90 episodes succeeded before and 37 do now, because many of the recorded grips hold only on a sticky knob. Policies trained on these demonstrations will probably be affected too. With a simple controller that grips the knob squarely, it is 16 of 20 before and 13 of 20 now.
- 9 small dials (2 ovens, 4 toaster ovens, 3 toasters) can no longer be turned with the Panda gripper. Their `frictionloss` of 0.75 N m looks too high for their size; with 0.1 they all turn. I left `frictionloss` alone because I found no published value.
- I did not test playback of recorded episodes.
- #250 makes the same kind of change for the sink's faucet handle; the two do not overlap.

