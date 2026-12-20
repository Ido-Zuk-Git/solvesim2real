# Fix nut_assembly-F01

## case
nut_assembly-R01. Kept part:
- P1 | joint-5 motor ctrlrange ±80 N·m; Franka rates joints 5–7 at 12 N·m | robosuite/models/assets/robots/panda/robot.xml:10

(P2 armature and P3 torque-rate limit were dropped in the case and are not part of this fix.)
Human's base decision: `BASE yes`. The fix starts from `demo.diff`: it makes the same one-number change, which gives the
same simulation, bit for bit (seed 0 state hash `7d7dcdb117d1…` in both `pjl/cases/nut_assembly-R01/runs/corrected`
and `runs/fixed`; the 20-seed joint-5 statistics match field for field, `evidence/j5_stats_fixed.json` vs the case's
`j5_stats_corrected.json`). On top of the demo it adds an upstream-style regression test, and it checks generality,
cost and level (below). The demo's note says a real fix should "also settle joints 1–4 (80 here, 87 at Franka)". I left
those unchanged on purpose: 80 N·m is *below* Franka's rated 87 N·m, so it never lets the model use more torque than the
real arm is rated for. That makes it no sim2real bug of the kind this case is about. Raising it to 87 would be a
separate change with its own effect on behaviour (see `## balance`).

## level
The cause: the Panda's MJCF actuator block (`robosuite/models/assets/robots/panda/robot.xml:10`) says joint 5's torque
motor has `ctrlrange="-80.0 80.0"`. robosuite takes the arm's torque limits from `actuator_ctrlrange`
(`robosuite/robots/robot.py:572–574`, comment "Torque limit values pulled from relevant robot.xml file"). Every
controller clips its torques to those limits (`robosuite/controllers/parts/controller.py:274`, `np.clip(torques,
self.actuator_min, self.actuator_max)`). MuJoCo then clamps `ctrl` to `ctrlrange` because `ctrllimited="true"`. So
the wrong number lives in the robot's model file and nowhere else.
- engine (MuJoCo) | change how ctrlrange clamps | not a bug: clamping ctrl to ctrlrange when ctrllimited is MuJoCo's
  documented behaviour (https://mujoco.readthedocs.io/en/stable/XMLreference.html#actuator-motor, attributes
  `ctrllimited` / `ctrlrange`: the control input is clamped to the range). MuJoCo applies exactly the limit the model
  gives it, so there is nothing to fix in the engine. Not chosen.
- simulator core | e.g. a per-robot torque-limit table in `robot.py` or the controller that overrides the XML | possible,
  but it would duplicate the limit the XML already holds and the core already reads correctly (robot.py:572–574). The
  core code is right; only its input is wrong. Not chosen.
- model defaults (the robot's model file) | set joint 5's ctrlrange to Franka's rated ±12 N·m, the value joints 6 and 7
  in the same file already use | this is where the cause lives. It is the robot's own data, not a global default
  shared by other robots or environments. It is right for every use of the Panda arm, because the maker's rating does
  not depend on the task: Franka lists τ_max joint 5 = 12 N·m for both FER and FR3
  (https://frankarobotics.github.io/docs/robot_specifications.html, joint-space limits table). franka_description's
  `joint_limits.yaml` gives joint5 effort 12.0. MuJoCo Menagerie's Panda uses forcerange ±12 on actuator 5. **Chosen.**
- special case | clip joint 5 only in some environments or controllers | not acceptable: the bug is in every
  environment that uses the Panda arm (`## generality`), and a per-scene patch would leave it everywhere else. Not
  chosen.

This is a correction of a model value that is wrong for every use of this robot, not a change of a global default.
The parameter rule's "applied only where it is right" condition is the clamp itself: it changes the simulation only at
steps where the controller asks for |τ5| > 12 N·m (the situation of the bug). Everywhere else the trajectory is
bit-identical (`## generality`).

## patch
Branch `pjl/nut_assembly-F01` in `pjl/fixes/runs/upstream`, commit 37d9b5f77ab489e1076e3bdd9d4e538dc0206bb1, based on
the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (upstream head at fix time, see `## upstream_status`).
`fix.diff` = `current.diff` = this patch (`base.diff` is empty; sha256 of fix.diff 6b51a03e…b379).
```diff
diff --git a/robosuite/models/assets/robots/panda/robot.xml b/robosuite/models/assets/robots/panda/robot.xml
index 369cd416..b5398794 100644
--- a/robosuite/models/assets/robots/panda/robot.xml
+++ b/robosuite/models/assets/robots/panda/robot.xml
@@ -7,7 +7,7 @@
     <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint2" name="torq_j2"/>
     <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint3" name="torq_j3"/>
     <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint4" name="torq_j4"/>
-    <motor ctrllimited="true" ctrlrange="-80.0 80.0" joint="joint5" name="torq_j5"/>
+    <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint5" name="torq_j5"/>
     <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint6" name="torq_j6"/>
     <motor ctrllimited="true" ctrlrange="-12.0 12.0" joint="joint7" name="torq_j7"/>
   </actuator>
diff --git a/tests/test_robots/test_panda_torque_limits.py b/tests/test_robots/test_panda_torque_limits.py
new file mode 100644
index 00000000..3499887c
--- /dev/null
+++ b/tests/test_robots/test_panda_torque_limits.py
@@ -0,0 +1,36 @@
+"""
+Checks that the Panda arm's joint torque limits do not exceed Franka's rated maximum joint torques.
+
+Franka specifies tau_max = 87, 87, 87, 87, 12, 12, 12 Nm for joints 1-7 (FER and FR3), see
+https://frankarobotics.github.io/docs/robot_specifications.html and franka_description's joint_limits.yaml.
+
+$ pytest -s tests/test_robots/test_panda_torque_limits.py
+"""
+from robosuite.models.robots import Panda
+
+FRANKA_TAU_MAX = {
+    "joint1": 87.0,
+    "joint2": 87.0,
+    "joint3": 87.0,
+    "joint4": 87.0,
+    "joint5": 12.0,
+    "joint6": 12.0,
+    "joint7": 12.0,
+}
+
+
+def test_panda_torque_limits():
+    model = Panda().get_model(mode="mujoco")
+    for i in range(model.nu):
+        joint = model.joint(model.actuator_trnid[i, 0]).name.split("_", 1)[-1]
+        if joint not in FRANKA_TAU_MAX:
+            continue
+        lo, hi = model.actuator_ctrlrange[i]
+        tau_max = FRANKA_TAU_MAX[joint]
+        assert model.actuator_ctrllimited[i], f"{joint}: torque is not limited"
+        assert -tau_max <= lo and hi <= tau_max, f"{joint}: ctrlrange [{lo}, {hi}] exceeds Franka's {tau_max} Nm"
+
+
+if __name__ == "__main__":
+    test_panda_torque_limits()
+    print("Panda torque limit test completed.")
```
How it was made: `git -C pjl/fixes/runs/upstream diff 5ce6643f 37d9b5f7 > pjl/fixes/nut_assembly-F01/runs/branch.diff`,
applied with `git apply --index` in `pjl/fixes/nut_assembly-F01/runs/sim` (made by `$CLONE … --base
pjl/cases/nut_assembly-R01/base.diff`), then `diff --cached pjl-base > fix.diff` and `diff --cached pjl-pinned >
current.diff` (corrector.md step 7).

## upstream_status
Upstream head at fix time: `git -C pjl/fixes/runs/upstream fetch origin master` → FETCH_HEAD =
5ce6643f3092639d08f7b0f90ed1c6a84f50552c, which is the pinned commit, so nothing has moved. `git log -- robosuite/models/assets/robots/panda/robot.xml`: the
joint-5 value has been in the file since it was created. No commit message or comment explains it.
Related (GitHub API search of ARISE-Initiative/robosuite issues and PRs for "panda torque limit", "torque limit",
"ctrlrange", "joint5"):
- https://github.com/ARISE-Initiative/robosuite/issues/853 (open): its last paragraph asks whether joint 5's ±80 N·m
  (vs ±12 N·m in Franka's spec) is intentional. No maintainer reply. This PR answers it.
- https://github.com/ARISE-Initiative/robosuite/pull/878 (open): Franka inertials and armature for the Panda. It
  touches `panda/robot.xml` only in the `<body>`/`<joint>` lines (hunks start at line 135; files: panda_gripper.xml,
  robot.xml, tests/test_robots/test_panda_inertials.py). It does not touch the `<actuator>` block, so it does not
  conflict with this fix. The case showed the 12 N·m limit is still exceeded with #878's values (11/20 seeds,
  j5_stats_pr878_inertials.json), so the two are complementary.
- https://github.com/ARISE-Initiative/robosuite/pull/855 (open): fingertip inertia only (panda_gripper.xml). Unrelated.

## tests
Script `pjl/fixes/nut_assembly-F01/runs/tests.sh` (`bash pjl/fixes/nut_assembly-F01/runs/tests.sh`). It runs on the export
without the fix (`sim/exports/robosuite-5ce6643f3092-pinned-nodiff`, before) and with it
(`sim/exports/robosuite-5ce6643f3092-pinned-6b51a03e1192092e`, after); logs `runs/tests_before.log`, `runs/tests_after.log`.

| test | before | after |
|---|---|---|
| pytest tests/test_robots | 199 passed, 52 skipped | 200 passed, 52 skipped (+ the new test) |
| pytest tests/test_grippers | 7 passed | 7 passed |
| pytest tests/test_controllers/test_composite_controllers.py | 1 failed, 47 passed, 6 skipped | 1 failed, 47 passed, 6 skipped |
| pytest tests/test_environments/test_all_environments.py | 1 passed | 1 passed |
| pytest tests/test_environments/test_env_determinism.py | 1 passed | 1 passed |
| script tests/test_controllers/test_linear_interpolator.py | completed, exit 0 | completed, exit 0 |
| script tests/test_controllers/test_variable_impedance.py | completed, exit 0 | completed, exit 0 |

The one failure is the same test on both sides and comes from the environment, not the fix:
`test_basic_controller_predefined_robots[None-GR1FixedLowerBody]`, "WHOLE_BODY_MINK_IK controller is specified, but
not imported or loaded" (mink is not installed, SCENE.md (not included)). Not run: `test_action_playback.py` and
`test_camera_transforms.py` need `h5py`, which the environment lacks, and they fail at collection on both sides.
`test_linear_interpolator.py` and `test_variable_impedance.py` call `argparse` at import, which breaks pytest collection
on both sides, so they were run as scripts, as their docstrings say. `tests/test_renderers` was not run (no renderer
in this setup).
New test `tests/test_robots/test_panda_torque_limits.py`: fails on the pinned commit ("AssertionError: joint5:
ctrlrange [-80.0, 80.0] exceeds Franka's 12.0 Nm", `PYTHONPATH=. $PY tests/test_robots/test_panda_torque_limits.py` in
the upstream clone with the robot.xml change stashed). It passes with the fix.
Style: black 22.10.0 and isort 5.13.2 (the versions in upstream's `.pre-commit-config.yaml`), installed in
`pjl/fixes/runs/style-venv`: `black --check` and `isort --check-only` on the new test both pass. robot.xml is
excluded from both by `pyproject.toml` (`extend-exclude = "robosuite/((models/assets)|…)"`).

## generality
Where the situation occurs (a Panda arm whose joint-5 limit is 80 N·m):
- Code search in the upstream clone: `grep -rn "robots/panda" robosuite --include=*.py` → only `Panda`
  (`models/robots/manipulators/panda_robot.py:18`) loads `robots/panda/robot.xml`. `grep -rn "class .*Panda"` →
  `PandaOmron(Panda)`, `PandaDexRH(Panda)`, `PandaDexLH(Panda)` (`models/robots/compositional.py:6,79,93`) inherit it.
  So the one file covers all four Panda robots registered in `robosuite/robots/__init__.py` (Panda, PandaOmron,
  PandaDexRH, PandaDexLH), in every environment (all 19 `robosuite.ALL_ENVIRONMENTS` accept the Panda).
- No other robot uses this file. `grep -rn ctrlrange robosuite/models/assets/robots/*/robot.xml | grep j5` lists each
  robot's own joint-5 limit (Baxter 15, IIWA 110, Jaco 30.5, Kinova3 32, Sawyer 9, Tiago 15, UR5e 28, XArm7 80).
  These are other robots with other ratings and are outside this case. Side remark: XArm7 has ±80 on all seven joints,
  and I did not check that against UFACTORY's ratings (no source read).

Run spread (`evidence/spread.py`, driven by `evidence/spread_driver.py`, summary `evidence/spread_summary.txt` from
`python3 evidence/spread_summary.py runs/spread/rows.json evidence/spread_summary.txt`; command:
`python3 pjl/fixes/nut_assembly-F01/evidence/spread_driver.py $PWD/pjl/fixes/nut_assembly-F01/runs/spread 5`). For each
config: seed 0, default controller, a "zero" episode (40 control steps of zero action) and a "random" episode (200
control steps of uniform random actions, `np.random.default_rng(0)`). Every physics step is logged with a state hash
over qpos/qvel/ctrl and the joint-5 actuator force. Five repeats per side. Hashes are identical across repeats for
every config.

| env | robots | episode | bit-identical w/o vs with fix | peak |τ5| without (N·m) | time |τ5|>12 without (s) | peak |τ5| with |
|---|---|---|---|---|---|---|
| Lift, Stack, Door, PickPlaceCan, NutAssemblySquare, ToolHang, Wipe | Panda | zero | yes (all 7) | 0.0012–0.0286 | 0 | same |
| Lift / Stack / Door / PickPlaceCan / NutAssemblySquare / ToolHang / Wipe | Panda | random | no | 80.0 each | 7.166 / 6.906 / 6.752 / 6.872 / 6.82 / 7.166 / 7.332 of 10 | 12.0 each |
| TwoArmLift, TwoArmHandover | Panda, Panda | zero | yes | ≤0.0215 | 0 | same |
| TwoArmLift / TwoArmHandover | Panda, Panda | random | no | 80.0, 80.0 | 7.05, 7.32 / 7.288, 7.378 | 12.0, 12.0 |
| Lift | PandaOmron | zero / random | yes / no | 0.0018 / 80.0 | 0 / 7.424 | 0.0018 / 12.0 |
| Lift | PandaDexRH | zero / random | yes / no | 0.0307 / 80.0 | 0 / 7.772 | 0.0307 / 12.0 |
| Lift | Sawyer | zero, random | yes, yes | n/a | n/a | n/a |
| Lift | UR5e | zero, random | yes, yes | (its own j5, 28 N·m limit) | | unchanged |
| Door | IIWA | zero, random | yes, yes | (its own j5, 110 N·m limit) | | unchanged |
| TwoArmLift | Sawyer, Sawyer | zero, random | yes, yes | n/a | n/a | n/a |

The bug occurs wherever the Panda arm gets ordinary non-trivial commands, in every environment and every Panda
variant tried. With the old limit, |τ5| reaches 80 N·m and stays above 12 N·m for 6.8–7.8 s of a 10 s random episode.
The fix covers all of them: with it, the peak |τ5| is exactly 12.0 N·m everywhere. Where the situation does not occur,
the trajectories are bit-identical, both for non-Panda robots and for Panda episodes whose torque demand stays under
12 N·m (zero action). This matches the case's own probe (`pjl/cases/nut_assembly-R01/evidence/generality.json`: a
single full-scale yaw command already gives 14.1–19.1 N·m in five environments). The condition under which the fix
changes anything is the one MuJoCo/robosuite evaluate themselves, |demanded τ5| > 12 N·m: no gate, no flag.

## cost
**This scene** (`bash pjl/fixes/nut_assembly-F01/runs/cost_scene.sh 3`): `$RUN --seed s --base
pjl/cases/nut_assembly-R01/base.diff --no-log` without and with `--diff pjl/fixes/nut_assembly-F01/fix.diff`, seeds 0 1 3 4 6
7 8 10 11 13 (cost_seeds = 10), interleaved (without, with per seed), 3 repeats. Every value is in
`evidence/cost_scene.txt` (`python3 evidence/cost_summary.py runs/cost evidence/cost_scene.txt`):

| seed | wall_s without | wall_s with | peak_rss_mb without | peak_rss_mb with |
|---|---|---|---|---|
| 0 | 2.60 2.54 2.57 | 2.55 2.53 2.56 | 784.5 783.3 774.9 | 781.1 779.8 781.7 |
| 1 | 2.52 2.52 2.51 | 2.50 2.58 2.50 | 780.7 779.0 786.3 | 780.4 778.7 778.4 |
| 3 | 2.53 2.56 2.55 | 2.54 2.55 2.59 | 777.9 780.3 781.2 | 783.2 779.0 781.7 |
| 4 | 2.49 2.49 2.53 | 2.54 2.46 2.49 | 779.1 778.5 782.1 | 782.3 779.1 778.5 |
| 6 | 2.70 2.72 2.70 | 2.69 2.71 2.68 | 783.1 777.9 778.5 | 779.3 780.9 778.8 |
| 7 | 2.51 2.52 2.50 | 2.59 2.53 2.52 | 777.3 779.8 779.0 | 781.1 779.4 780.8 |
| 8 | 2.47 2.47 2.50 | 2.46 2.47 2.57 | 783.6 780.2 778.0 | 780.6 779.8 782.5 |
| 10 | 2.58 2.57 2.62 | 2.62 2.53 2.53 | 780.0 779.0 779.0 | 779.2 779.5 780.8 |
| 11 | 2.54 2.50 2.51 | 2.54 2.51 2.54 | 783.5 779.7 779.6 | 780.9 781.1 779.1 |
| 13 | 2.52 2.56 2.54 | 2.51 2.51 2.52 | 780.4 781.9 781.8 | 780.9 780.4 779.6 |

wall_s median 2.530 s without vs 2.535 s with: **+0.20 %**. Per-seed median ratio: median −0.19 %, range −1.94 to
+1.20 %. Noise (max/min − 1 over repeats of the same seed and side) is 1.59 % median, 4.47 % max. peak_rss_mb median
779.9 vs 780.4 MB: +0.06 % (noise 0.33 % median). The fix is active in this scene (all 10 seeds change trajectory:
matches_baseline True → False). Every hash is stable over the repeats.

**Other environments** (the spread above; end-to-end process wall time around `pjl/capped.sh $PY spread.py …`, peak
RSS from `/usr/bin/time -l`; 5 interleaved repeats per side; every value in `evidence/spread_summary.txt`). Median wall
s without → with (difference), median peak RSS MB without → with:

| env | robots | fix active | wall (s) | Δ wall | RSS (MB) | Δ RSS |
|---|---|---|---|---|---|---|
| Lift | Panda | yes (random ep.) | 1.922 → 1.918 | −0.21 % | 908.9 → 907.5 | −0.15 % |
| Stack | Panda | yes | 1.969 → 1.954 | −0.76 % | 911.4 → 908.3 | −0.34 % |
| Door | Panda | yes | 1.927 → 1.924 | −0.16 % | 884.7 → 883.8 | −0.10 % |
| PickPlaceCan | Panda | yes | 2.037 → 2.071 | +1.67 % | 878.2 → 877.0 | −0.14 % |
| NutAssemblySquare | Panda | yes | 2.088 → 2.049 | −1.87 % | 885.4 → 885.5 | +0.01 % |
| ToolHang | Panda | yes | 2.093 → 2.121 | +1.34 % | 905.9 → 905.2 | −0.08 % |
| Wipe | Panda | yes | 2.035 → 2.022 | −0.64 % | 845.2 → 847.8 | +0.31 % |
| TwoArmLift | Panda, Panda | yes | 2.517 → 2.547 | +1.19 % | 1243.9 → 1243.5 | −0.03 % |
| TwoArmHandover | Panda, Panda | yes | 2.514 → 2.536 | +0.88 % | 1205.6 → 1210.6 | +0.41 % |
| Lift | PandaOmron | yes | 2.233 → 2.278 | +2.02 % | 1133.8 → 1132.4 | −0.12 % |
| Lift | PandaDexRH | yes | 2.202 → 2.192 | −0.45 % | 1384.3 → 1376.8 | −0.54 % |
| Lift | Sawyer | no | 1.933 → 1.963 | +1.55 % | 1094.9 → 1093.7 | −0.11 % |
| Lift | UR5e | no | 1.983 → 1.994 | +0.55 % | 840.7 → 842.1 | +0.17 % |
| Door | IIWA | no | 1.800 → 1.776 | −1.33 % | 1035.4 → 1036.8 | +0.14 % |
| TwoArmLift | Sawyer, Sawyer | no | 2.599 → 2.598 | −0.04 % | 1567.5 → 1561.7 | −0.37 % |

All configs pooled: median 2.078 → 2.053 s (−1.20 %). The largest difference is +2.02 % (PandaOmron). Its own
repeats spread 2.219–2.326 s without, which is 4.8 %, so the +2.02 % is inside the noise and still under the 5 % limit.
Non-Panda robots, where the model is byte-for-byte unchanged, show the same size of differences (+1.55 %, −1.33 %).
That is the noise floor. No environment comes near the 5 % limit. There is no cost to minimise: the change edits one
number in a model file, and MuJoCo applies the clamp on every step whatever the bound is.

## correctness
Key measurement (the case's: peak |τ5| over the 20 scene seeds, `bash pjl/fixes/nut_assembly-F01/runs/stats.sh`, which runs
the case's `j5_stats.py` on the fix's export → `evidence/j5_stats_fixed.json`): peak |τ5| = 12.0 N·m in 20/20 seeds,
0 steps above 12 N·m, also after t = 0.5 s (as is: 30.2/57.2/80.0 N·m min/median/max, > 12 N·m in 20/20,
`pjl/cases/nut_assembly-R01/evidence/j5_stats_as_is.json`). Every field equals the demo correction's
`j5_stats_corrected.json`. Only two fields are new: `peak_abs_tau5_after_0p5s_Nm` 12.0 and
`time_over_12_after_0p5s_s` 0.0, which the case's script writes but the older file lacked.
Physics: the motor's output limit is now the maker's rated maximum joint torque for joint 5, 12 N·m
(https://frankarobotics.github.io/docs/robot_specifications.html; franka_description `robots/fer/joint_limits.yaml`
joint5 effort 12.0). Joint 5 shares the small drive of joints 6–7 (gear ratio 80 vs 120 for joints 1–4,
franka_description `robots/fer/dynamics.yaml`), and those joints already have 12 N·m in this file. The explanation's
argument (case `explanation.html` #physics, #fix) is unchanged: the fix is the demo correction.
Side effects, seed 0 (`$PY evidence/side_effects.py pjl/cases/nut_assembly-R01/runs/as_is
pjl/fixes/nut_assembly-F01/runs/fixed evidence/side_effects.txt`), as is → fixed:
- peak |τ| joints 1–7: 80/80/80/64.84/72.98/12/12 → 80/80/80/66.18/12.00/12/12 N·m. Only joint 5 changes its limit.
  Joints 1–3 reach their 80 N·m bound in both runs, which is below Franka's 87 N·m rating.
- MuJoCo warnings: 0 of every type in both. Solver iterations max 13 → 12, mean 3.46 → 3.16.
- kinetic energy max 3.10 → 3.77 J. Mechanical energy range [179.80, 195.76] → [172.33, 197.57] J. Max arm |qvel| 1.754
  → 1.534 rad/s. Min contact distance −10.08 → −7.88 mm. qpos/qvel finite.
- The arm follows a different path, because the inputs are open-loop actions recorded on the as-is model: the
  wrist turns more slowly at the start (case j5_seed0.txt), the gripper misses the square nut, and the nuts stay on the
  table (nuts_on_pegs 2 → 0 at seed 0; 6/20 seeds still succeed, 14/40 nuts). That is the expected result of
  replaying fixed inputs on corrected dynamics, as the case's strongest objection already discusses. It is no new
  unreal behaviour: no warnings, no instability, energies of the same size.
- The other environments (spread): with the fix, |τ5| ≤ 12.0 N·m everywhere. 75 runs on the fixed side, all completed
  (rc 0), hashes deterministic. Trajectories are unchanged wherever the demand stays under 12 N·m.
- Real-robot consequence: a closed-loop controller on the Panda now saturates joint 5 at 12 N·m like the real arm. Users
  whose OSC gains relied on the excess will see a slower wrist, which is the sim2real point of the fix.

## interactions
Fixes already approved: none (`pjl/history.md (not included)` is empty; the case's `base.diff` is empty), so no code is shared and no
earlier key measurement needs checking. With the new current version: `$RUN --seed 0 --out
pjl/fixes/nut_assembly-F01/runs/current --base pjl/fixes/nut_assembly-F01/current.diff --no-log` → state hash
7d7dcdb117d1f130…, identical to the `--base base.diff --diff fix.diff` run (`runs/fixed`). So this case's key
measurement on the current version is the one in `## correctness`.

## video
- `evidence/key.mp4` (as is | fixed, wide camera, seed 0, t = 0–8 s: the same camera, seed and window as the case's
  `evidence/key.mp4`; 483 kB):
  `$VIDEO pjl/cases/nut_assembly-R01/runs/as_is pjl/fixes/nut_assembly-F01/runs/fixed --out
  pjl/fixes/nut_assembly-F01/evidence/key.mp4 --cam wide --t0 0 --t1 8 --labels "as is" "fixed"`,
  where `runs/fixed` = `$RUN --seed 0 --out pjl/fixes/nut_assembly-F01/runs/fixed --base
  pjl/cases/nut_assembly-R01/base.diff --diff pjl/fixes/nut_assembly-F01/fix.diff`.
- `evidence/key_poster.png`: frame at 4.5 s (`$PJL_FFMPEG -ss 4.5 -i evidence/key.mp4 -frames:v 1 …`). As is, the hand
  holds the square nut above the table. Fixed, the hand is beside the nut, which lies on the table.

## balance
The change is one number in the robot's model file plus one small regression test. There are no knobs, flags, gates
or new code paths. The fix acts only where the controller asks for more than 12 N·m at joint 5, and that condition is
the existing MuJoCo/robosuite clamp. Trades made:
- Joints 1–4 left at 80 N·m (Franka: 87 N·m). Raising them would match the datasheet exactly, but it is a separate
  change. It goes in the other direction (it gives the arm more torque, not less) and changes trajectories wherever
  joints 1–3 hit 80 N·m, as they do in this scene (`## correctness`). 80 N·m never exceeds the real rating, so it is
  not part of this bug. It is mentioned in the PR text for the maintainers to decide.
- The test checks every Panda arm joint against Franka's table (|ctrlrange| ≤ rating), not only joint 5. That costs
  no extra complexity and guards the other joints against the same kind of copy error.
- Not taken from this case: the torque-rate limit (P3, a libfranka interface check) and the armature (P2, PR #878).

## pr_text
Limit Panda joint 5 torque to Franka's rated 12 Nm

The Panda's joint-5 torque actuator has `ctrlrange="-80.0 80.0"`, the same as the large joints 1–4. Franka rates
joints 5–7 at 12 Nm: tau_max = 87, 87, 87, 87, 12, 12, 12 Nm for both FER and FR3
([robot specifications](https://frankarobotics.github.io/docs/robot_specifications.html), joint-space limits;
`franka_description` `joint_limits.yaml`: joint5 effort 12.0). Joint 5 has the same small drive as joints 6 and 7
(gear ratio 80 vs 120, `franka_description` `dynamics.yaml`), and those joints already use ±12 Nm in this file. MuJoCo
Menagerie's Panda also limits actuator 5 to ±12 Nm.

Because robosuite takes the arm's torque limits from `actuator_ctrlrange` and the controllers clip to it, the
simulated wrist can currently apply up to 80 Nm, and with the default OSC controller it does. In NutAssembly (20
seeded pick-and-place episodes), |tau_5| exceeds 12 Nm in every episode, with a median peak of 57 Nm. In Lift, Stack,
Door, PickPlaceCan, NutAssemblySquare, ToolHang, Wipe, TwoArmLift and TwoArmHandover, and with PandaOmron and
PandaDexRH, 10 s of random actions drive |tau_5| to the 80 Nm cap and keep it above 12 Nm for about 7 s.

This also answers the question at the end of #853.

Changes:
- `robosuite/models/assets/robots/panda/robot.xml`: joint-5 motor `ctrlrange` ±80 → ±12 Nm.
- `tests/test_robots/test_panda_torque_limits.py`: new test. No Panda arm actuator may exceed Franka's rated joint
  torque (fails before this change, passes after).

Effect:
- All robots built on the Panda arm (Panda, PandaOmron, PandaDexRH, PandaDexLH) get the corrected limit. Other robots
  are untouched (bit-identical trajectories for Sawyer, UR5e, IIWA in our runs).
- Panda trajectories change only at steps where the controller asks joint 5 for more than 12 Nm. Episodes that never do
  (e.g. zero action) are bit-identical.
- Run time and memory are unchanged within noise (NutAssembly, 10 seeds × 3 interleaved repeats: wall +0.2 %, RSS
  +0.06 %; 15 env/robot configurations: within ±2 %, the same as the noise on unchanged robots).
- Policies or demonstrations tuned on the old limit may behave differently, since the wrist can no longer give more
  than 12 Nm, as on the real arm.

Tests: `pytest tests/test_robots tests/test_grippers tests/test_controllers/test_composite_controllers.py
tests/test_environments/test_all_environments.py tests/test_environments/test_env_determinism.py` give the same results
before and after, apart from the new test. The only failure, GR1FixedLowerBody, needs mink and also fails on master.
black/isort clean.

Not changed: joints 1–4 stay at ±80 Nm, which is below Franka's 87 Nm. Happy to raise them to 87 here or in a separate
PR if you prefer to match the datasheet exactly. This PR is independent of #878 (inertials/armature): it touches a
different part of `robot.xml`, and the 12 Nm limit is still exceeded with #878's values.

