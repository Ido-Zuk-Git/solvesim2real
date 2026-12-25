# Fix two_arm_lift-F02

## case
two_arm_lift-R02; no separate parts. The Sawyer model's base cylinder and first-link sphere touch with a gap of exactly 0, so rounding error switches on a friction brake on `right_j0`.
The human's base decision: BASE yes. The fix keeps the demo's one `<exclude>`; it adds a comment and a regression test. New here: the survey of every other robot, the comparison of levels, the cost.

## level
Cause: two collision shapes of neighbouring links, copied from Rethink's description without Rethink's list of disabled pairs. It lives in the Sawyer model file. MuJoCo then tests the pair because the base is fixed to the world.
- engine | let MuJoCo's parent-child filter also apply when the parent is fixed to the world | feasible, not acceptable | the exception is documented and intended: "they cannot belong to a parent and a child body, unless the parent is the world body" (https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/computation/index.rst, Filtering, item 3). It is what keeps a hinged door from passing through a fixed wall. The same page gives `<exclude>` as the way to name single pairs. Not an engine bug, so no engine build was tried.
- simulator core, wide rule | robosuite excludes every link jointed to a fixed part from all fixed parts (MuJoCo's own rule without the exception) | feasible, not acceptable | it would also stop testing pairs that are not neighbours, such as an arm against its pedestal or the GR1's arms against its fixed torso and legs: 92 such shape pairs in `evidence/survey_as_is.md`
- simulator core, narrow rule | robosuite generates an exclude for each jointed parent / child body pair of every fixed-base robot | feasible, not chosen | it needs new code in the core, and today only the Sawyer has such a pair that touches (`## generality`), so the result would be the same as this fix
- model, shapes | shrink the sphere, for example by 1 um | feasible, not chosen | bit-identical to the exclusion on 10 seeds (case, `evidence/gap1um.md`), but the number is arbitrary and departs from the maker's shapes
- model, exclusion list | one `<exclude>` in `sawyer/robot.xml` | **chosen** | this is the missing information itself: Rethink's list disables exactly this pair as "Adjacent" (https://raw.githubusercontent.com/RethinkRobotics/sawyer_moveit/master/sawyer_moveit_config/srdf/sawyer_base.srdf.xacro, line 92). robosuite's Baxter, GR1 and Spot models already carry such lists. It follows the robot into every environment.
- special case (per environment or controller) | none needed

This is not a change of a parameter or a default: no option, solver setting or shared value changes.

## patch
Branch `pjl/two_arm_lift-F02` in `pjl/fixes/runs/upstream`, commit 81540835f9ee6ca8021182de1624d722fc3d518b, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c.
```diff
diff --git a/robosuite/models/assets/robots/sawyer/robot.xml b/robosuite/models/assets/robots/sawyer/robot.xml
index d0cef836..13b82d74 100644
--- a/robosuite/models/assets/robots/sawyer/robot.xml
+++ b/robosuite/models/assets/robots/sawyer/robot.xml
@@ -261,4 +261,8 @@
       </body>
     </body>
   </worldbody>
+  <contact>
+    <!-- These two shapes touch exactly at the base joint; Rethink's own collision list disables the pair as well -->
+    <exclude body1="right_arm_base_link" body2="right_l0"/>
+  </contact>
 </mujoco>
\ No newline at end of file
diff --git a/tests/test_robots/test_all_robots.py b/tests/test_robots/test_all_robots.py
index da22a8dc..155a1433 100644
--- a/tests/test_robots/test_all_robots.py
+++ b/tests/test_robots/test_all_robots.py
@@ -3,9 +3,13 @@ Tests the basic interface of all robots.
 
 This runs some basic sanity checks on the robots, namely, checking that:
     - Verifies that all single-arm robots have properly defined contact geoms.
+    - Verifies that no fixed-base arm collides with itself in its initial pose.
 
 Obviously, if an environment crashes during runtime, that is considered a failure as well.
 """
+import pytest
+
+import robosuite as suite
 from robosuite.robots import ROBOT_CLASS_MAPPING, FixedBaseRobot, LeggedRobot, WheeledRobot
 
 
@@ -25,6 +29,20 @@ def _test_contact_geoms(robot):
         assert isinstance(geom, str), f"The geom {geom} is of type {type(geom)}, but should be {type('placeholder')}"
 
 
+@pytest.mark.parametrize("robot", ["Baxter", "IIWA", "Jaco", "Kinova3", "Panda", "Sawyer", "UR5e", "XArm7"])
+def test_no_arm_self_collision(robot):
+    env = suite.make("Lift", robots=robot, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
+    env.reset()
+    arm_geoms = set(env.robots[0].robot_model.contact_geoms)
+    contacts = [
+        (env.sim.model.geom_id2name(contact.geom1), env.sim.model.geom_id2name(contact.geom2))
+        for contact in env.sim.data.contact[: env.sim.data.ncon]
+    ]
+    env.close()
+    self_collisions = [pair for pair in contacts if arm_geoms.issuperset(pair)]
+    assert not self_collisions, f"{robot} collides with itself: {self_collisions}"
+
+
 if __name__ == "__main__":
     # test_single_arm_robots()
     test_all_robots()
```

## upstream_status
Upstream head at fix time: 5ce6643f3092639d08f7b0f90ed1c6a84f50552c, the pinned commit (`git fetch origin master`, 2026-12-25). The defect is still there.
Related issues or PRs: none found. Searched on GitHub in ARISE-Initiative/robosuite: "sawyer collision exclude", "right_l0", "self-collision", "exclude contact robot", "adjacent link contact", "sawyer stuck joint", "RethinkMount collision", and "sawyer" in titles (9 results, titles read). In google-deepmind/mujoco: "filterparent world body", "parent child filter world static parent contact"; the titles found do not report this exception as a bug.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/two_arm_lift-F02 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py sim/env-5ce6643f3092/bin/python` (with `MUJOCO_GL=egl`; the two kept results were made with `--jobs 3`, both versions at the same time)
- before: 261 passed, 58 skipped, 1 failed, 2 errors. After: 269 passed, 58 skipped, 1 failed, 2 errors. The only changes are the 8 new tests (absent -> passed).
- The failure and the errors are the same on both sides: `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]` fails; `test_action_playback.py` and `test_camera_transforms.py` cannot be imported here.
- New: `test_no_arm_self_collision` in `tests/test_robots/test_all_robots.py`, for 8 fixed-base robots. With the model change taken out, `[Sawyer]` fails and the other 7 pass.
- Style: black 22.10.0 and isort 5.13.2 leave the changed Python file as it is (`.xml` assets are not covered by either).

## generality
The situation: a link jointed to a part that is fixed to the world, both with collision shapes, not excluded, and touching.
- **All robots** (`evidence/survey.py`; 200 random joint positions each, in Lift; Sawyer also on three other bases, in Stack). Parent / child pairs that MuJoCo tests exist in six arms:

| robot | touching as is | smallest gap | with the fix |
|---|---|---|---|
| Sawyer, default pedestal | 200/200 | -1.7e-13 mm | never tested |
| Sawyer, NullMount | 197/200 | 0 | never tested |
| Sawyer, RethinkMinimalMount | 0/200 | 5.6e-14 mm: decided by rounding | never tested |
| UR5e | 0/200 | 3.6e-6 mm | unchanged |
| XArm7 | 0/200 | 0.2 mm | unchanged |
| Panda, PandaDexRH, PandaDexLH | 0/200 | 1.0 mm | unchanged |

  On OmronMobileBase the Sawyer's base is not fixed to the world, so MuJoCo skips the pair by itself. `GR1FixedLowerBody` could not be built here (it needs the optional `mink`).
- **UR5e** is the closest other case: its two meshes nearly touch. The pair was never in contact at 2001 angles on each of 23 robot placements in 7 one-arm and 4 two-arm environments (`evidence/sweep_ur5e_as_is.md`), nor at 5000 random base positions, yaws and angles with either of MuJoCo's two convex collision routines (`evidence/placements.md`). The bug does not occur there, so that model is left alone.
- **All environments with the Sawyer** (`evidence/sweep_sawyer_as_is.md`, `evidence/sweep_sawyer_fixed.md`): as is, the pair touches at every angle on 15 of 23 placements and at 213 of 2001 angles on the 8 "opposed" ones; with the fix, at none.
- **Episodes** (`evidence/generality.md`; 10 s of the same random commands): with the Sawyer in 12 environment set-ups the pair touches in 18-100 % of the control steps as is and in 0 % with the fix. The other 24 episodes (12 other robots in Lift, Panda in 11 further set-ups, Baxter in TwoArmLift) are bit-identical.
- **This scene's Panda variants:** `panda` and `panda_parallel`, seeds 0-9: 20 of 20 state hashes equal the stored baseline.
- **Not covered, a different defect:** the Robotiq grippers' inner knuckle and finger shapes overlap by up to 8.5 mm at the start pose (IIWA, Kinova3, UR5e, Tiago; `evidence/survey_as_is.md`). Those links are not jointed to a fixed part. It was not studied here and is a lead for the Scout.

## cost
`python3 pjl/cost.py --out pjl/fixes/two_arm_lift-F02/runs/cost --fix pjl/fixes/two_arm_lift-F02/fix.diff --env ...`, with the 20 `--env` of `runs/scripts/cost.sh`, run alone:

"pass: run time +0.3 % (98 % interval -0.5 to +0.7 %, limit 5 %) over 20 environments, 218 runs; open: Wipe_Sawyer"

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene_sawyer | 15 | 5.15 | 5.24 | +1.2 % | 1416 | 1421 |
| scene_panda | 3 | 4.60 | 4.59 | -1.7 % | 1151 | 1146 |
| Lift_Sawyer | 3 | 0.65 | 0.67 | +0.7 % | 1035 | 1036 |
| Stack_Sawyer | 3 | 0.70 | 0.70 | +2.4 % | 1023 | 1049 |
| Door_Sawyer | 3 | 0.65 | 0.65 | +1.2 % | 1047 | 1036 |
| NutAssembly_Sawyer | 3 | 0.91 | 0.92 | +0.8 % | 1030 | 1037 |
| PickPlace_Sawyer | 3 | 0.91 | 0.92 | +0.6 % | 1034 | 1021 |
| Wipe_Sawyer | 40 | 0.70 | 0.73 | +5.4 % | 871 | 873 |
| ToolHang_Sawyer | 3 | 0.81 | 0.82 | +0.3 % | 1061 | 1062 |
| TwoArmLift_opposed_Sawyer | 3 | 1.39 | 1.38 | -0.7 % | 1458 | 1464 |
| TwoArmLift_parallel_Sawyer | 3 | 1.42 | 1.39 | -2.5 % | 1381 | 1429 |
| TwoArmPegInHole_opposed_Sawyer | 3 | 1.00 | 0.98 | -1.8 % | 1147 | 1151 |
| TwoArmHandover_opposed_Sawyer | 3 | 1.37 | 1.36 | -1.4 % | 1403 | 1412 |
| TwoArmTransport_opposed_Sawyer | 3 | 2.08 | 2.07 | -0.6 % | 1462 | 1489 |
| Lift_Panda | 3 | 0.65 | 0.65 | +0.4 % | 838 | 843 |
| Lift_UR5e | 3 | 0.86 | 0.86 | -0.5 % | 799 | 803 |
| Lift_Baxter | 3 | 1.18 | 1.18 | -0.3 % | 1128 | 1116 |
| Lift_GR1ArmsOnly | 3 | 1.15 | 1.14 | +0.6 % | 1625 | 1625 |
| Lift_PandaOmron | 3 | 0.92 | 0.91 | -1.7 % | 1049 | 1029 |
| TwoArmPegInHole_opposed_Panda | 3 | 0.98 | 0.99 | +0.3 % | 1053 | 1068 |

The bug occurs in the 13 rows with the Sawyer and not in the other 7. The timed `rollout.py` rows give the time of the 200 steps, without start-up. Peak memory: the medians differ by -20 to +48 MB, with both signs, which is noise: single runs of one version spread by up to 177 MB (`scene_sawyer`). The largest difference, TwoArmLift parallel (+48 MB, 3 pairs), did not repeat in 6 more pairs: -127, +41, -4, +24, -44, +50 MB (`runs/mem_extra.txt`).

**Open: Wipe with the Sawyer, median +5.4 % over 40 pairs.** This median is above 5 %, but its interval does not lie above the limit, so the tool leaves it undecided. The difference is real and is not the cost of the exclusion:
- The physics is faster. The same recorded states stepped with both compiled models: `mj_step` takes 4.4 % and 5.8 % less time with the fix (`evidence/wipe_same_state.md`).
- The extra time is in Wipe's own `reward()`. It skips its wiping part whenever the arm touches anything (`wipe.py:432`). As is, the false contact triggers that in 200 of 200 steps for every seed tried; with the fix, in 4 to 90 of 200. So `reward()` goes from 5 ms to 53-87 ms per episode under the profiler, while the rest of `step()` gets 2-4 % faster (`evidence/wipe_profile.md`).
- The Panda, which never had this contact, already spends 62-82 ms there. The Sawyer now runs the reward code that Wipe is meant to run.
- It cannot be made smaller within this fix, which adds no computation. Speeding up Wipe's reward would be a separate change.

## correctness
- **Key measurement** (`evidence/miss.md`, `evidence/flips.md`): seed 2, the hands miss the bar by 12.5 and 14.7 mm instead of 24.1 and 22.6 mm, and the pot is lifted 196 mm instead of 0. Seeds 0-19: "10 of 20 results change (0 success to failure, 10 failure to success); a harmless change flips 2 of 40: flips". Success goes from 9 to 19 of 20. Seed 1 still fails (the pot is tipped before the fingers close).
- **Same as the accepted demo:** the state hashes of logged seeds 0-9 equal the demo correction's, 10 of 10, so the case's other measurements hold for this fix.
- **Physics:** the exact gap is 310 - 70 - 240 = 0 mm at every joint angle, so no approach of the two shapes is ever hidden by the exclusion. Both shapes still collide with everything else.
- **The joint is free, and real contacts remain:** at a constant 80 N m the joint reaches 2.1-2.25 rad/s in all six environments, against 0.0004 rad/s in five of them as is (`evidence/torque/table.md`). In Door and TwoArmLift parallel it then stops, because the arm meets the door frame or the other robot (`evidence/stops.md`).
- **robosuite's own controller in Lift**, hand told to move sideways for 2 s: joint 0 turns 0.47-0.48 rad (`evidence/lift_push_fixed.csv`), against 0.0002 rad as is (case).
- **Wipe did not work with the Sawyer, and now does** (found while explaining the cost). Wipe treats any contact of the arm as a collision, and by default ends the episode there (`wipe.py:432` and `:722`). As is, the false contact ends every episode after 1 of 200 steps; with the fix it runs all 200, like the Panda (`evidence/wipe_done.md`: zero action, seeds 0-2). With early termination ignored and random commands, 200 of 200 steps counted as collisions as is, 4 to 90 with the fix, and 27 to 75 for the Panda (`evidence/wipe_profile.md`, seeds 0-3). No marker was wiped in these random episodes in any version; a real wiping policy was not tested.
- **Side effects:** no solver warnings in any of the 36 episodes, before or after. The Sawyer's largest joint speed under random commands changes in both directions (2.7-4.0 rad/s as is, 2.8-5.4 rad/s fixed), as expected when a locked joint moves. The freed joint can pass the real 1.74 rad/s limit at full torque, because robosuite enforces no joint speed limit on it; that is separate from this contact.
- **Still wrong in both versions:** the Sawyer model's too large air drag (case, `evidence/drag.md`).

## interactions
No earlier approved fixes (`pjl/history.md (not included)`), so `current.diff` equals `fix.diff`.
With the new current version (`$RUN --variant sawyer --seed 2 --base pjl/fixes/two_arm_lift-F02/current.diff --no-log`): state hash equal to the run with `--diff fix.diff`; success 1, pot 196.3 mm above the table, tilt 0.1 degrees.

## video
`evidence/key.mp4` (0.5 MB), as is | fixed, seed 2, camera `front`, 1-11 s, the same as the case's clip; the right side is a run with `fix.diff`.
```bash
$RUN --variant sawyer --seed 2 --out pjl/fixes/two_arm_lift-F02/runs/fixed --base pjl/cases/two_arm_lift-R02/base.diff --diff pjl/fixes/two_arm_lift-F02/fix.diff
$VIDEO pjl/cases/two_arm_lift-R02/runs/as_is pjl/fixes/two_arm_lift-F02/runs/fixed --out pjl/fixes/two_arm_lift-F02/evidence/key.mp4 --cam front --t0 1 --t1 11 --labels "as is" "fixed"
```
All other measurements: `runs/scripts/all.sh` and `runs/scripts/cost.sh`.

## balance
One line of model data plus a comment; no knob, flag, gate or code path. What was given up: a rule in the core would also protect a future robot model with the same mistake. The new test covers that instead for the listed robots, at no run time.

## pr_text
Exclude the Sawyer base / first link collision pair

## What this does
Fixes a false self-collision that brakes, and in most environments locks, the Sawyer's base joint `right_j0`. (🐛 Bug)

In `sawyer/robot.xml` the base cylinder (`base_col`, top at 0.24 m) and the sphere of the first link (`link0_collision`, lowest point at 0.08 + 0.23 - 0.07 = 0.24 m) touch with a gap of exactly zero at every angle of the joint. MuJoCo normally skips parent / child contacts, but [not when the parent is fixed to the world](https://mujoco.readthedocs.io/en/3.9.0/computation/index.html), as this base is. Rounding error then decides whether there is a contact, and its friction holds the joint.

- With a constant 80 Nm (the motor limit) on `right_j0` and the other joints held, it turns at 0.0004 rad/s in `Lift`, `Stack`, `Door`, `NutAssembly` and `TwoArmLift` (parallel). In `TwoArmLift` (opposed) the contact comes and goes, and the joint averages 0.9 rad/s. Without the contact it reaches 2.1-2.25 rad/s in all of them.
- `Wipe` counts this contact as an arm collision, so with the Sawyer every episode ends after its first step (with the default `early_terminations`). With this change a zero-action episode runs to its horizon, as it does with the Panda.
- Rethink's own collision list [disables this pair](https://github.com/RethinkRobotics/sawyer_moveit/blob/master/sawyer_moveit_config/srdf/sawyer_base.srdf.xacro#L92) as "Adjacent". This PR adds the same exclusion, in the way the Baxter, GR1 and Spot models already do.

**Behaviour change:** Sawyer trajectories change in every environment, because the joint can now move. Results or policies recorded with the Sawyer may need to be redone. In 24 test episodes with other robots the trajectories are bit-identical.

## How it was tested
- Added `test_no_arm_self_collision` in `tests/test_robots/test_all_robots.py`: no fixed-base arm may touch itself in its initial pose. It fails for the Sawyer without the change and passes for all 8 robots with it.
- Full test suite before and after: no other test changes its result.
- A scripted two-Sawyer `TwoArmLift`, seeds 0-19: 9 of 20 lifts succeed before, 19 of 20 after, and none is lost.
- Run time over 20 environment / robot pairs: +0.3 % (98 % interval -0.5 to +0.7 %). `Wipe` with the Sawyer is about 5 % slower (median +5.4 %), because its reward code is no longer skipped on every step; `mj_step` itself is about 5 % faster there.

## How to checkout & try? (for the reviewer)
```bash
python -m pytest tests/test_robots/test_all_robots.py
```
```python
import robosuite as suite

env = suite.make("Lift", robots="Sawyer", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
env.reset()
model, data = env.sim.model, env.sim.data
print([(model.geom_id2name(c.geom1), model.geom_id2name(c.geom2)) for c in data.contact[: data.ncon]])
# before: includes the pair robot0_base_col / robot0_link0_collision
```

