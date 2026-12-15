# Fix cube_lifting-F01

## case
Case cube_lifting-R01.
- Kept part: P1. The global options leave the held cube's friction soft, so it creeps under a steady load and turns about 3 °/s in the closed, motionless gripper (robosuite/models/assets/base.xml:4).
- Dropped by the case: P2 (pad solref) and P3 (impratio "not a separate bug ... it is part of the mechanism of P1").

Base decision: `BASE no`. So the fix does not build on demo.diff (a global `noslip_iterations="10"`); I designed it from the cause. Designs built and measured:
- the demo's global NoSlip;
- NoSlip applied only while an object is held (v2–v6);
- a larger impratio applied only while an object is held (v7, the version reviewed first);
- after the return: v7 plus a change to `clear_objects`. It takes the objects that single-object environments park out of the task space out of collision checking (final). The Reviewer measured v7 at +6.3 % run time on full-length PickPlaceCan episodes. Section 1 of evidence/cost_return.md shows why: more than half of that cost is the extra solver work on three parked objects that never stop colliding with the floor.

## level
**Cause.** MuJoCo's soft-constraint friction. Each friction row of an elliptic-cone contact has regulariser R_f = R_n / impratio (MuJoCo 3.9.0 engine_core_constraint.c:2140–2141 in `mj_makeImpedance`, `R[i+1] = R[i]/mju_max(mjMINVAL, m->opt.impratio)`; solreffriction only changes the reference acceleration, lines 2093–2096). A friction force therefore needs a slip velocity proportional to R_f, and a persistent tangential load gives a steady creep inside the friction cone. MuJoCo documents this as intended:
- Overview, "Softness and slip" (https://mujoco.readthedocs.io/en/stable/overview.html#softness-and-slip): gradual slip "cannot be avoided"; "using the Newton solver with elliptic friction cones and large value of impratio is the recommended way of reducing slip"; NoSlip for "stronger slip suppression", where "the simulation may become less robust".
- google-deepmind/mujoco#3328, maintainer: "This is WAI".

robosuite sets the options of every model in base.xml:4 (`impratio="20" cone="elliptic"`, Newton by default). At impratio 20 the held cube still creeps at 2.93 °/s (case). So the cause lives in the simulator's choice of contact options, and it matters only where an object is held. The fix is in the simulator core: it applies MuJoCo's recommended remedy automatically where the bug occurs. impratio is one global option: there is no per-contact or per-island friction regulariser in MuJoCo 3.9 (same source lines), so while it is raised it also stiffens every other contact in the scene. The second part of the patch removes the one place where that costs a lot: contacts that should not exist at all.
- **engine** | Make friction stick exactly, make NoSlip consistent with equality constraints, or add a per-contact impratio. | Not acceptable or not needed here:
  - exact sticking contradicts the documented soft-contact design (Overview above; #3328 "WAI"), so there is no engine bug;
  - NoSlip keeps equality forces fixed while it re-solves friction, which google-deepmind/mujoco#2430 says cannot be avoided;
  - a per-contact impratio would be a new engine feature, not a bug fix;
  - I read the source in pjl/fixes/runs/mujoco (tag 3.9.0): engine_solver.c `solNoSlip` and `PrimalSearch`, engine_core_constraint.c `mj_makeImpedance`, `mj_isDual`/`mj_projectConstraint`, engine_forward.c `mj_fwdConstraint`. No engine branch or build was made.
- **simulator core** | **Chosen, two parts.**
  1. `ManipulationEnv.step` raises `opt.impratio` to `GRASP_IMPRATIO = 3e3` for the steps in which a gripper holds an object, and restores the model's value afterwards. "Holds" means a movable body, not part of a robot, touches both the left and the right finger side (`important_geoms`) of one gripper, evaluated from the contacts at the start of the step.
  2. `MujocoEnv.clear_objects` (used by single-object PickPlace and NutAssembly) also takes the cleared objects' geoms out of collision checking, and restores them at the next call. Parked at (10, 10, 10), they otherwise fall onto the floor and keep making contacts for the whole episode, never settling. As is, that already takes a third of the constraint solver's time in PickPlaceCan (step2 0.694 vs 0.454 ms per env.step). With impratio raised, their line search takes 4× more evaluations (12.7 → 50.7 per island per substep), more than half of part 1's extra solver time there (evidence/cost_return.md, section 1).

  Feasible and acceptable:
  - part 1 applies MuJoCo's recommended slip reduction exactly where the bug occurs: the creep drops to 0.118° per 5 s hold in the case's key measurement (14.65° as is); trajectories are bit-identical whenever nothing is held; it works for equality-coupled grippers, unlike NoSlip;
  - part 2 changes nothing in the task: the parked objects are far away and are never observed or rewarded;
  - with both parts, run time is within +5 % on every environment measured at its default horizon (cost);
  - ManipulationEnv is the base class of every manipulation environment and the one class that knows the grippers. MujocoEnv owns `clear_objects`. So each part is handled once for all environments.
- **simulator core, rejected variants** |
  - NoSlip (10 iterations) only while held (v2–v6, runs/v*.diff). It works for grippers without equality constraints (seed 1 hold 0.272°), but costs more: +10.0 % per held env.step against +1.8 % / +3.1 % for impratio 1e3 / 1e4 in the same held state (evidence/cost_profile.md); +7.6 % end-to-end in 260-step PickPlaceCan runs against +3.6 % for impratio 3e3 (evidence/cost_ppcan_by_setting.md). It also breaks equality-coupled fingers: RobotiqThreeFinger lifted 13/30 instead of 19/30 (runs/gen3).
  - Part 1 alone (v7) with a smaller GRASP_IMPRATIO. It does not fit the run-time limit: 1000-step PickPlaceCan, 10 interleaved runs each: 3e3 +6.2 %, 1e3 +8.7 %, 300 +5.8 % (evidence/cost_return.md, section 2). Any raise makes the parked objects' solve more expensive: line-search evaluations 20.4 at impratio 100, against 12.7 at 20.
  - Solver options while held (ls_tolerance, tolerance): they do not reduce the evaluations (50.0–59.8; cost_return.md, section 1).
  - Parking the objects apart, or at rest on the floor, instead of disabling their contacts: they still keep colliding (2.0–2.9 iterations per substep; cost_return.md, section 1). Gravity compensation cannot hold them in place, because the compiled model has `ngravcomp = 0`.
- **model defaults** | A global `noslip_iterations="10"` (the demo) or a larger global impratio in base.xml. | Not acceptable: the default is not clearly wrong in general. A global change alters every contact of every scene while nothing is held. With global NoSlip, all 11 random no-grasp trajectories change, and the RobotiqThreeFinger grasp lifts 0/10 instead of 7/10 (evidence/global_default.txt).
- **special case** | Stiffer pad/finger contact parameters (solref) in panda_gripper.xml. | Not acceptable. It does not remove the creep (pad timeconst 0.02 s: 2.25 °/s; 0.004 s: 1.93 °/s; as is 2.84–2.93 °/s; case P2), and it would be per gripper.

## patch
Branch `pjl/cube_lifting-F01` in `pjl/fixes/runs/upstream`, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (= upstream master head, fetched again after the return: FETCH_HEAD 5ce6643f). Two commits:
- ff7454a35a8f8d7cf62e392bf3bbe1b96d7a77ce, part 1 (unchanged since the first review);
- 22c130f8b2b3060bd367a32d5a50aa060106ac39, part 2.

The branch diff (`git diff 5ce6643f 22c130f8`) equals fix.diff and current.diff (base.diff is empty; index lines aside).
```diff
diff --git a/robosuite/environments/base.py b/robosuite/environments/base.py
index 09d6c299..46942ea6 100644
--- a/robosuite/environments/base.py
+++ b/robosuite/environments/base.py
@@ -267,6 +267,8 @@ class MujocoEnv(metaclass=EnvMeta):
 
         # Create the simulation instance
         self.sim = MjSim.from_xml_string(xml)
+        # geoms of the objects cleared out of the task space (see clear_objects) and their original contact settings
+        self._cleared_contacts = None
 
         # run a single step to make sure changes have propagated through sim state
         self.sim.forward()
@@ -593,13 +595,28 @@ class MujocoEnv(metaclass=EnvMeta):
         Clears objects with the name @object_names out of the task space. This is useful
         for supporting task modes with single types of objects, as in
         @self.single_object_mode without changing the model definition.
+        Cleared objects also make no contacts until they are cleared no more: otherwise they keep colliding with the
+        floor far away, which costs constraint solver time at every step.
         Args:
             object_names (str or list of str): Name of object(s) to remove from the task workspace
         """
         object_names = {object_names} if type(object_names) is str else set(object_names)
+        model = self.sim.model
+        # restore the contacts of the objects cleared before (a soft reset keeps the model)
+        if getattr(self, "_cleared_contacts", None) is not None:
+            geoms, contype, conaffinity = self._cleared_contacts
+            model.geom_contype[geoms] = contype
+            model.geom_conaffinity[geoms] = conaffinity
+        bodies = []
         for obj in self.model.mujoco_objects:
             if obj.name in object_names:
                 self.sim.data.set_joint_qpos(obj.joints[0], np.array((10, 10, 10, 1, 0, 0, 0)))
+                bodies.append(model.body_name2id(obj.root_body))
+        # every geom of the cleared objects
+        geoms = np.flatnonzero(np.isin(model.body_rootid[model.geom_bodyid], bodies))
+        self._cleared_contacts = (geoms, model.geom_contype[geoms].copy(), model.geom_conaffinity[geoms].copy())
+        model.geom_contype[geoms] = 0
+        model.geom_conaffinity[geoms] = 0
 
     def visualize(self, vis_settings):
         """
diff --git a/robosuite/environments/manipulation/manipulation_env.py b/robosuite/environments/manipulation/manipulation_env.py
index 15140327..3cccb9a0 100644
--- a/robosuite/environments/manipulation/manipulation_env.py
+++ b/robosuite/environments/manipulation/manipulation_env.py
@@ -8,6 +8,10 @@ from robosuite.robots import ROBOT_CLASS_MAPPING, FixedBaseRobot, MobileRobot
 from robosuite.robots.legged_robot import LeggedRobot
 from robosuite.utils.observables import Observable, sensor
 
+# MuJoCo impratio (ratio of frictional to normal constraint impedance) used while a gripper holds an object
+# (see ManipulationEnv.step)
+GRASP_IMPRATIO = 3e3
+
 
 class ManipulationEnv(RobotEnv):
     """
@@ -215,6 +219,83 @@ class ManipulationEnv(RobotEnv):
         vis_set.add("grippers")
         return vis_set
 
+    def _setup_references(self):
+        """
+        Sets up references to important components. In addition to the superclass references, stores lookup tables
+        used to detect a held object (see @_object_held): the finger side of each geom and the bodies that can be held.
+        """
+        super()._setup_references()
+
+        model = self.sim.model
+        self._finger_side = None
+        geom_names = set(model.geom_names)
+        # finger side of each geom: 2 * i + 1 (left) or 2 * i + 2 (right) for the i-th gripper, 0 for other geoms
+        finger_side = np.zeros(model.ngeom, dtype=int)
+        gripper_roots = []
+        for robot in self.robots:
+            for arm in robot.arms:
+                gripper = robot.gripper[arm]
+                gripper_roots.append(model.body_name2id(gripper.root_body))
+                geoms = gripper.important_geoms
+                left, right = (
+                    [
+                        model.geom_name2id(g)
+                        for g in set(geoms.get(f"{side}_finger", []) + geoms.get(f"{side}_fingerpad", [])) & geom_names
+                    ]
+                    for side in ("left", "right")
+                )
+                if left and right:
+                    finger_side[left] = 2 * len(gripper_roots) - 1
+                    finger_side[right] = 2 * len(gripper_roots)
+        if not finger_side.any():
+            return
+        self._finger_side = finger_side
+        # bodies that can be held: movable bodies outside the kinematic trees of the robots that carry the grippers
+        self._holdable = (model.body_weldid != 0) & ~np.isin(model.body_rootid, model.body_rootid[gripper_roots])
+
+    def step(self, action):
+        """
+        Takes a step in simulation with control command @action (see the superclass method).
+
+        MuJoCo's soft contacts never stick exactly: a friction force needs a small slip velocity, so an object held
+        still in a gripper under a steady load (e.g. gravity acting off its grasp axis) creeps at a constant rate,
+        well inside its friction cone. The slip velocity is proportional to the softness of the friction constraints,
+        which is the softness of the normal constraint divided by impratio; a large impratio is MuJoCo's recommended
+        way to reduce slip (https://mujoco.readthedocs.io/en/stable/overview.html#softness-and-slip). It is raised to
+        GRASP_IMPRATIO for this step only while a gripper holds an object (see @_object_held), and the model's own
+        setting is restored afterwards, so simulation is unchanged while no object is held.
+        """
+        opt = self.sim.model.opt
+        model_impratio = opt.impratio
+        if self._object_held():
+            opt.impratio = max(model_impratio, GRASP_IMPRATIO)
+        try:
+            return super().step(action)
+        finally:
+            opt.impratio = model_impratio
+
+    def _object_held(self):
+        """
+        Checks whether a gripper holds an object: a movable body that is not part of a robot and touches both the left
+        and the right finger side of a gripper.
+
+        Returns:
+            bool: True if any gripper holds an object
+        """
+        ncon = self.sim.data.ncon
+        if self._finger_side is None or ncon == 0:
+            return False
+        contact_geoms = self.sim.data.contact.geom[:ncon]
+        # finger side touched by each contact and the body on the other side, as seen from either side
+        sides = self._finger_side[contact_geoms]
+        bodies = self.sim.model.geom_bodyid[contact_geoms[:, ::-1]]
+        touching = (sides > 0) & self._holdable[bodies]
+        if not touching.any():
+            return False
+        touches = set(zip(bodies[touching].tolist(), sides[touching].tolist()))
+        # held: the same body touches the left (odd) and the right (next even) side of a gripper
+        return any(side % 2 == 1 and (body, side + 1) in touches for body, side in touches)
+
     def _get_obj_eef_sensor(self, prefix, obj_key, fn_name, modality):
         """
         Creates a sensor function that returns the relative position between the object specified by @obj_key
```

## upstream_status
Upstream head after the return: `git -C pjl/fixes/runs/upstream fetch origin master` gives FETCH_HEAD = 5ce6643f3092 = the pinned commit. So nothing has changed since: base.xml:4 is still `impratio="20"`, ManipulationEnv still has no slip handling, and `clear_objects` (base.py:591) still only moves the objects.

Related issues and PRs:
- robosuite issues/PRs searched on GitHub for "noslip", "slip", "impratio", "grasp slip", "object slipping": none about held-object creep (the only hit, #310, is unrelated). `impratio="20"` has been in base.xml since the initial release (case S7).
- MuJoCo https://github.com/google-deepmind/mujoco/issues/3328: a pinched object creeps inside the cone; "This is WAI"; creep ∝ 1/impratio.
- MuJoCo https://github.com/google-deepmind/mujoco/issues/565: the maintainer suggests NoSlip for gradual slip.
- MuJoCo https://github.com/google-deepmind/mujoco/issues/2430: NoSlip with equality constraints breaks the coupling. This is why NoSlip was rejected.
- MuJoCo https://github.com/google-deepmind/mujoco/issues/2423: NoSlip with frictionloss + damping.

Upstream standards used:
- CONTRIBUTING.md: `python -m pytest`, black + isort pre-commit, Google docstrings.
- .pre-commit-config.yaml: black 22.10.0, isort 5.13.2 (line length 120, pyproject.toml).
- .github/workflows/run-tests.yaml: flake8 E9,F63,F7,F82 strict, then `--exit-zero --max-complexity=10 --max-line-length=127`; pytest.
- .github/PULL_REQUEST_TEMPLATE.md for the PR text.
- Tests: CONTRIBUTING.md asks for a new test "when it is appropriate". In the latest merged bug fix, ARISE-Initiative/robosuite PR #816 ("Fix Wipe table height drifting across resets"), the maintainer wrote "can you remove the extra test file and I will approve" (`gh api repos/ARISE-Initiative/robosuite/issues/816/comments`). So the patch adds no test file. The regression test (scripts/test_grasp_hold.py, pytest style) is in the PR text.

## tests
Upstream suite, as in upstream CI (`pytest` without arguments; two test modules parse `sys.argv`), in `pjl/fixes/runs/upstream`:
`git checkout <ref>; MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTEST_ADDOPTS="-p no:cacheprovider -rfEs --continue-on-collection-errors" CAP=8G ../../../capped.sh $PY -m pytest`
(logs runs/pytest_pin.txt, runs/ret/pytest_branch2.txt)
- pin 5ce6643f: 261 passed, 1 failed, 58 skipped, 2 collection errors.
- final branch 22c130f8: 261 passed, 1 failed, 58 skipped, 2 collection errors.
- The failed and skipped tests and the errors are the same lists on both sides (`diff` of the sorted `FAILED/ERROR/SKIPPED` lines is empty). All of them come from the environment, not the fix:
  - `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]` fails with "WHOLE_BODY_MINK_IK controller is specified, but not imported or loaded" (mink is not installed);
  - test_action_playback.py and test_camera_transforms.py cannot be imported (no h5py in the simulator's venv).
- Both processes exit with a segmentation fault (exit 139) after printing the summary, at EGL/GLFW teardown.

Style, on the two changed files (runs/review/lintenv: black 22.10.0, isort 5.13.2, flake8):
- `black --check`: both files unchanged;
- `isort --check-only`: clean;
- `flake8 --select=E9,F63,F7,F82`: 0;
- `flake8 --exit-zero --max-complexity=10 --max-line-length=127` on base.py: the same 4 warnings as at the pin (F401 XMLError, E501 line 207, F841 render_context, E203), none in the changed lines; manipulation_env.py as in the first review (only the pre-existing F401 at line 9).

Regression test, scripts/test_grasp_hold.py (not in the patch, see upstream_status; given in the PR text). `MUJOCO_GL=disabled PYTHONPATH=<export> $PY -m pytest -q -s scripts/test_grasp_hold.py`:
- as-is export: fails, the cube turns 14.896° in 3 s (runs/test_grasp_hold_A.txt);
- part 1 export: passes, 0.027° (runs/test_grasp_hold_F.txt). Part 2 is not reached in Lift: same Lift trajectories with and without it (Lift grasp state hash 0ae6f9ec in runs/ret/t2 and t4; scene hash 5f4a2a3f).

Part 2 checks, scripts/park_check.py:
- single-object PickPlace with soft resets (`--soft --resets 6`, PickPlace with single_object_mode=1, hard_reset=False; runs/ret/park/soft_FP.json): after every reset the active object's geoms have their model contact settings again (contype/conaffinity {0, 1}: visual 0, collision 1). It rests in the bin with 4 contacts (z 0.860–0.895 m), and the cleared objects have contype/conaffinity 0;
- details under correctness.

## generality
**Where the situation occurs.** An object squeezed between two finger sides of a gripper under a tangential load (gravity off the grasp axis, an accelerating arm). Every ManipulationEnv environment can produce it (Lift, Stack, PickPlace*, NutAssembly*, Door, Wipe, ToolHang, TwoArm*), with every robot and gripper, because the creep comes from the engine's soft friction rows and robosuite's global options, not from one model. Found by:
- reading the grippers' `important_geoms` (robosuite/models/grippers/*.py) and base.xml:4;
- surveying the equality constraints in every compiled model (scripts/neq_survey.py → evidence/equality_survey.json);
- a spread of scripted grasp-lift-hold runs and random-action runs, as is (A) vs fixed (F), on the exports (scripts/spread.py, generality2.sh, lift_success.sh, lift_r3f.sh, lift_perturbed.sh).

**The condition** (evaluated by the simulator at every env.step, from the contacts at its start): some movable body (`body_weldid != 0`) touches both the left and the right finger side of one gripper (`important_geoms` left/right_finger and left/right_fingerpad), and that body is not in the kinematic tree of a robot carrying a gripper. When it is true, `opt.impratio = max(model value, 3e3)` for that step. When it is false, nothing is changed, and the step is exactly the upstream step.

**Covered, condition true while holding.** Hold rotation of the object relative to the grip site over 5 s, seeds 0–9, median / max over the seeds lifted on both sides. Source: evidence/lift_success_10seeds.md; seeds 0–2 in runs/gen9, 3–9 in runs/lift9 and runs/coupled9. These runs used the part 1 export, pinned-df2f85d3da480b18. Part 2 does not act in Lift/Stack/PickPlace-grasp trajectories of the robot and the held object, beyond solver tolerance; see correctness.

| config | lifted as is → fixed | as is median / max | fixed median / max |
|---|---|---|---|
| Lift, Panda + PandaGripper | 10 → 10 | 8.04° / 23.68° | 0.07° / 0.09° |
| Lift, RethinkGripper | 7 → 7 | 4.47° / 5.55° | 0.05° / 0.07° |
| Lift, Robotiq85Gripper | 4 → 5 | 10.03° / 24.24° | 1.92° / 12.91° |
| Lift, Sawyer (Rethink) | 10 → 10 | 5.64° / 28.45° | 0.11° / 0.23° |
| Lift, Kinova3 (Robotiq85) | 3 → 5 | 13.19° / 29.83° | 0.65° / 3.36° |
| Stack | 10 → 10 | 6.80° / 24.12° | 0.09° / 0.13° |
| PickPlaceCan | 10 → 10 | 0.33° / 1.09° | 0.07° / 0.16° |
| Lift, Robotiq140Gripper (equality-coupled; IIWA's default) | 10 → 10 | 8.29° / 14.83° | 0.16° / 1.85° |
| Lift, RobotiqThreeFingerGripper (coupled) | 7 → 5 | 4.30° / 4.87° | 2.27° / 13.40° |
| Lift, RobotiqThreeFingerDexterousGripper (coupled) | 9 → 9 | 6.22° / 8.92° | 2.45° / 7.97° |

Spread seeds 0–2 also cover IIWA (Robotiq140): 1.28/1.08/10.59° → 0.03/0.16/0.16°, all lifted (evidence/generality.md).

The Reviewer's own runs, objects I had not run (runs/review/gen): Milk 21.24 → 0.27°, 11.59 → 0.04°; Cereal 26.51 → 0.36°; Bread 31.90 → 0.12° and 2.50 → 0.88°; Bread s2 0.05 → 3.00° (a different, weaker grasp sliding at the friction limit). The full-length timing runs of the final fix (evidence/cost_return.md, section 3) give hold rotations, as is → final:
- PickPlaceCan 6.63 → 0.90°;
- PickPlaceMilk 21.21 → 0.72°;
- Lift (1 cm off centre) 41.46 → 0.05°;
- Stack (1 cm off centre) 8.77 → 2.75°.

Lift success:
- Robotiq85 and Kinova3 with perturbed grasp offsets (0, ±0.1 mm; 60 paired runs): 21/60 → 28/60, none lost, 7 gained (evidence/lift_robotiq85_perturbed.txt);
- RobotiqThreeFinger at offsets 0.0099/0.01/0.0101 m: 19/30 → 15/30, 5 lost and 1 gained; the Dexterous variant: 9/10 → 9/10 (evidence/lift_r3f_offsets.md);
- over all 201 paired scripted grasp runs (runs/gen9, lift9, coupled9, lift9p, r3f9; held on both sides): hold rotation smaller in 103, larger (by > 0.05°) in 12; lifts gained 8, lost 7.

**Where the fix does worse than as is**, checked against Coulomb's law (scripts/hold_trace.py → evidence/hold_traces/; scripts/trace_grasp.py → evidence/r3f_s8_closing.txt; scripts/slide_onset.py and snap_replay.py → evidence/slide_onset/). Friction use = |f_t|/(μ f_n) of the loaded contacts (f_n > 0.5 N):
- **RobotiqThreeFinger lifts lost** (s2, s8 and their ±0.1 mm offsets): the condition first becomes true while the three fingers are still closing (seed 8: step 86). With the stiffer friction the cube no longer slips deeper into the hand while the fingers close. They stop on it at a shallower grasp (finger joint 1.05 vs 1.16 rad), with less normal force (17–23 N vs 27–29 N over steps 95–109), and the cube twists out of it when the lift starts (steps 110–114).
- **RobotiqThreeFinger seed 7** (13.40°; as is 4.30°): from 8.5 to 11.0 s nearly every loaded contact is at the friction limit (use 1.00) while the cube turns 1.06° → 13.0°; then the contacts fall inside the cone (0.24–0.81) and it stops.
- **Robotiq85 seed 5** (12.91°; as is 6.05°) and **Robotiq85 −0.1 mm seed 5** (19.58°; as is 3.75°). Return point 2, evidence/slide_onset/README.md. The cube creeps inside the cone (use 0.14–0.52, slip 0.003–0.004 mm/s, 1 Newton iteration) until 11.670 s (10.50 s at −0.1 mm). In one 2 ms substep the cube's four contact forces then drop from 9.75/2.57 N to 0.54/0 N, with the same contact points and penetrations, and the passive inner-finger joints are kicked to −6.2 / +1.1 rad/s. Only then does the cube slide, at the friction limit. That substep is:
  - not the impratio switching: the condition is true at every step of the hold;
  - not a solver artefact: the replay from the saved state is identical with tolerance 1e-15, 1000 iterations, or without warmstart;
  - not caused by the impratio value: the replay with impratio 20 collapses the same way (0.35/0.83 N, −5.98 rad/s).

  The trigger is the Robotiq85 model's own linkage:
  - its passive joints are coupled only by a soft fixed tendon whose range (±1) is permanently exceeded (length 1.85–2.05);
  - the joints have no damping;
  - its inner finger and inner knuckle interpenetrate by 9.07 mm with about 141 N;
  - at 11.670 s that self-collision gains two contact points, which kicks the finger off the cube.

  With the fix the linkage is folded deeper (inner finger −0.48 vs −0.38 rad as is; self-penetration 9.1 mm vs 0.63 mm) because the grasp forms differently while closing. The slide is a loss of grasp at the friction limit, started by an unreal linkage event of the gripper model, not by the change. Follow-up outside this fix: model the 2F-85 linkage as a closed chain (as robosuite's Robotiq140 does with equality constraints).
- Smaller cases: RobotiqThreeFingerDexterous s1 5.37° → 7.97°, Robotiq140 s7 0.78° → 1.85°, Kinova3 (−0.1 mm) s5 0.63° → 2.10°, Robotiq85 (+0.1 mm) s0 1.18° → 1.98°.
- **Largest remaining creep, Kinova3 seed 0** (3.36°; as is 29.83°): every loaded contact stays inside the cone (0.12–0.63) and the rate falls over the hold. So it is the creep, 9× smaller than as is but not zero. It scales as 1/impratio (1e3: 8.48°, 3e3: 3.36°, 1e4: 1.79°, 3e4: 0.73°, 1e5: 0.19°; evidence/impratio_sweep.md).

**Not covered, condition false, trajectories bit-identical to upstream** (evidence/generality.md):
- XArm7Gripper and BDGripper: their `important_geoms` name geoms that do not exist in their models, a pre-existing upstream bug, so they have no finger sides. Follow-up: correct those names.
- SuctionGripper: holds by adhesion, not between finger sides.
- JacoThreeFinger (+Dexterous), Inspire and Fourier hands: the scripted policy cannot grasp the cube with them. Their finger sides exist and the condition is evaluated. The robot-body exclusion keeps the Inspire hand's own links from counting as a held object.
- Other robots need the robosuite_models package, which is not installed here. Robots in the spread: Panda, Sawyer, Kinova3, UR5e, IIWA, Jaco, Baxter.

**Where the situation does not occur:** all 17 random-action runs give 0 held steps and bit-identical trajectories: Lift, Stack, NutAssembly, PickPlace, Door, Wipe, ToolHang, Lift with Sawyer/Jaco/Kinova3/IIWA/UR5e, the 4 TwoArm environments with Panda,Panda, and TwoArmLift with Baxter (evidence/generality.md). Final export: Door random, 500 steps, identical state hash 463ab79a as is and fixed, 10 runs each (runs/ret/t4). Part 2 does not apply to these environments (they do not call `clear_objects` except PickPlace and NutAssembly in single-object mode, the only callers: `grep -rn clear_objects robosuite`).

**Part 2, where it applies:** single-object PickPlace (PickPlaceCan/Milk/Bread/Cereal, PickPlaceSingle, single_object_mode 1 and 2) and single-object NutAssembly (NutAssemblySquare/Round). It applies only to the objects that environment has cleared. The task object, the robot, the bins and the pegs are untouched.

The fix does not reach code that drives a raw MjSim without ManipulationEnv.step, e.g. robosuite's GripperTester.

## cost
Full commands, every value and the profiles: evidence/cost_return.md; raw per-run JSON in runs/ret/t1–t6 and runs/ret/scene; tables runs/ret/t*_table.md. Method:
- one process per run, interleaved per repetition, single BLAS/OpenMP thread;
- `process_s` = end-to-end wall time of the simulation process;
- full-length episodes at the environments' default horizon (1000 env.steps): grasp, lift, then hold to the end, as the Reviewer measured. The policy is the Reviewer's runs/review/grasp_run.py, copied to scripts/grasp_time.py.

**Final fix vs as is** (export pinned-6e285116fb5e8dd7 vs pinned-nodiff). The environments where the fix is active come from batch t6: 20 interleaved repetitions per side, all 8 configs in each repetition (runs/ret/t6, runs/ret/t6_table.md). `hold_s` is the active phase, the 840 hold steps after the lift.
| environment | fix active | n/side | process_s median as is → fixed | difference of medians | paired median | active phase hold_s, medians / paired | peak RSS | batch |
|---|---|---|---|---|---|---|---|---|
| PickPlaceCan, 1000 steps | yes (held from ~step 90) | 20 | 9.431 → 9.416 s | **−0.2 %** | +0.6 % | +0.3 % / +0.3 % | −0.1 % | t6 |
| PickPlaceMilk, 1000 steps | yes | 20 | 9.583 → 9.213 s | **−3.9 %** | −2.8 % | −1.2 % / −1.7 % | +0.0 % | t6 |
| Lift, 1 cm off-centre grasp, 1000 steps | yes | 20 | 8.367 → 8.380 s | **+0.2 %** | +0.2 % | −0.3 % / +0.8 % | −0.1 % | t6 |
| Stack, 1 cm off-centre grasp, 1000 steps | yes | 20 | 8.876 → 8.771 s | **−1.2 %** | −1.0 % | −1.2 % / −1.0 % | +0.3 % | t6 |
| NutAssemblyRound, 1000 steps (grasp fails on both sides) | no (part 2 only) | 10 | 9.482 → 9.210 s | **−2.9 %** | −2.3 % | −1.7 % (medians) | +1.7 % | t4 |
| Door, random actions, 500 steps | no (identical trajectory) | 10 | 4.918 → 4.969 s | **+1.0 %** | −0.4 % | | +1.9 % | t4 |
| the scene, `run.py --no-log` wall_s, seeds 0–9 × 3 | yes | 30 | 3.560 → 3.585 s | **+0.7 %** | +0.7 % | | −1.1 % | scene |

The earlier, smaller batches of the same configs agree (process_s medians / paired):
- PickPlaceCan: +0.5 % / +0.8 %, n = 15, t3;
- PickPlaceMilk: +2.3 % / −2.2 %, n = 15, t3;
- Lift: +0.0 % / +1.9 %, n = 10, t4;
- Stack: −0.7 % / −0.2 %, n = 10, t5.

In each batch, every config gives one state hash over all its runs, and the same hold rotations as in t6.

Noise (same-side quartile spread): 1–6 % of the median (t6: 1–5 %). Quartiles of every config are in evidence/cost_return.md. Scene, sums over 30 runs: 108.64 → 111.69 s (+2.8 %, dominated by single slow runs on both sides). Result: **within +5 % on every environment measured, including the full-length holds where the fix is active.** Peak memory is unchanged within ±2 %.

**Why part 1 alone exceeded the limit, and how much each part costs** (PickPlaceCan, 1000 steps, 15 interleaved runs each, runs/ret/t3):
- part 1 alone: +9.3 % (paired +12.6 %; the Reviewer measured +6.3 %, and my 10-run batch t1 +6.2 %);
- part 2 alone: −2.7 % (paired −3.4 %);
- both vs part 2 alone, i.e. part 1's own cost once the parked objects make no contacts: +3.3 % (paired +4.0 %);
- both vs as is: +0.5 % (paired +0.8 %).

In the profile (evidence/cost_return.md, section 1), part 1 raises step2 from 0.694 to 1.141 ms per env.step. Of that, the parked objects take 0.243 ms (their line search 12.7 → 50.7 evaluations per substep), and the held can's own solve 0.204 ms (0.454 → 0.658 ms without the parked objects). The held object's extra Newton iterations (1–3 → 3–3.5) are the inherent price of stiffer friction. Smaller GRASP_IMPRATIO values do not make part 1 fit: 300 is +5.8 %, 1e3 +8.7 % (section 2). Other objects that rest normally cost nothing extra: Stack's second cube on the table takes 1.0 iteration with or without the fix.

**Where the cost comes from and why it is as small as it can be.**
- Where nothing is held: only `_object_held` on the contacts, 11.5 µs per env.step (runs/profile), about 0.2 % of a held PickPlaceCan env.step.
- While holding: more Newton iterations on the held object's island (inherent to stiffer friction; the NoSlip alternative costs more). Part 2 removes the parked objects' contacts, which would otherwise multiply the cost.
- Part 2 itself: one numpy selection and two array writes per `clear_objects` call, i.e. per reset, not per step.

## correctness
**Key measurement** (case: cube rotation relative to the hand, seed 1), final fix:
- `$PY pjl/run.py --seed 1 --out pjl/fixes/cube_lifting-F01/runs/ret/key_fixdiff --base pjl/cases/cube_lifting-R01/base.diff --diff pjl/fixes/cube_lifting-F01/fix.diff`;
- `$PY pjl/run.py --seed 1 --out pjl/fixes/cube_lifting-F01/runs/ret/key_current --base pjl/fixes/cube_lifting-F01/current.diff`;
- then `$PY pjl/fixes/cube_lifting-F01/scripts/keymetric.py <run>`. Both runs give state hash 5f4a2a3f6e977ef1, the same as the version reviewed first.

Results:
- 5.7 s → end: 24.54° as is → 0.368°;
- hold 8.85–13.85 s: 14.65° → 0.118°, i.e. 2.93 → 0.024 °/s;
- cube_height_mm 99.74 → 100.00.

The NoSlip design gave 0.317° / 0.272°, impratio 1e4 0.603° / 0.059°, and the demo 0.34° / 0.27° (evidence/impratio_sweep.md).

**Physics of part 1.** The steady creep speed of a friction row is proportional to its regulariser R_f = R_n/impratio (level). Raising impratio from 20 to 3e3 while held divides R_f by 150. The measured hold creep falls from 2.93 to 0.024 °/s (factor 124), and across settings it falls ∝ 1/impratio (evidence/impratio_sweep.md). The normal rows (R_n), the cone, μ and every other contact parameter stay the same, so Coulomb's law with the same coefficients still decides between sticking and sliding. Grasps that cannot carry the load still slide at the friction limit (generality), and objects that can be held stay put, as a real grasp does (case: T/N = 0.58 needed, μ̄ ≥ 1.79 available). This is MuJoCo's documented, recommended way to reduce slip (Overview, "Softness and slip"). It reduces the creep but does not make it exactly zero: the residual is 0.024 °/s here and largest on Kinova3 seed 0 (3.36° per 5 s hold, contacts inside the cone).

Why 3e3:
- smaller values: impratio 1e3 does worse than as is on two grasps (Robotiq85 seed 0: 19.98° vs 3.97°; Kinova3 seed 5: 17.21° vs 5.38°), which 3e3 fixes (0.39°, 0.35°), and smaller values do not save run time (cost);
- 1e4 fixes more creep but costs more (PickPlaceCan step2 1.398 vs 1.141 ms; 260-step runs +6.3 %);
- 1e5 is worse on Panda (seed 1 hold 0.668°).

**Part 2.** A parked object is moved to (10, 10, 10), far from the task. It is never observed (its sensors are disabled in single-object mode, pick_place.py:729–735) and never rewarded (PickPlace checks it for being in a bin, which it is not on either side). Taking it out of collision only removes contacts no task needs:
- what changes: the parked objects no longer land on or collide with the floor (contype/conaffinity 0 in runs/ret/park/soft_FP.json). Their trajectories, and with them the episode's full state hash, change;
- robot and task object (scripts/park_check.py, hash of every other dof and the reward after every env.step, 1000 steps; runs/ret/park/):
  - NutAssemblyRound: bit-identical as is vs part 2 (223b57a2 on all four exports; the scripted grasp fails on both);
  - PickPlaceCan / PickPlaceMilk: not bit-identical, but they agree to solver tolerance: lift 138.22 vs 138.23 mm and 102.50 vs 102.48 mm; reward sums equal (0.0).

    The parked objects' constraint rows are solved in separate islands, but robot and task object still differ at the last digits; I did not trace why.
- with part 1: the held-can rotation is 0.9043° (part 1) vs 0.9042° (both) (runs/ret/t3);
- soft resets restore the contacts of the object that becomes active (tests).

**Side effects, scene seed 1, as is → fixed** (part 2 is not reached in the scene; same state hash as the version reviewed first; `$PY scripts/side_effects.py pjl/cases/cube_lifting-R01/runs/as_is runs/final_s1`, evidence/side_effects_s1.jsonl):
- solver warnings 0 → 0;
- Newton iterations after 5.7 s, mean / max: 1.09 / 7 → 2.45 / 13;
- contacts after 5.7 s: 0–12 → 0–12;
- cube contacts with f_n > 1 N, friction use median 0.39 → 0.50 (max 1.00 → 1.00);
- max cube penetration 0.84 → 0.99 mm;
- mechanical energy over the hold: first and last values 186.196 → 186.561 J as is, 186.196 → 186.562 J fixed; max deviation 0.365 → 0.366 J.

**Side effects across the spread:**
- no run failed (no failures.txt in runs/gen9, lift9, coupled9, lift9p, r3f9);
- trajectories are bit-identical wherever nothing is held and `clear_objects` is not used;
- the grasps that end worse are listed under generality: all at the friction limit except the creep cases, and the Robotiq85 slides start in that gripper model's linkage;
- `model.opt.impratio` is 20 after each step of the regression test, so saved model XML (`mjCModel::CopyBack` copies `m->opt`, user_model.cc) is unchanged;
- part 2 restores contype/conaffinity at the next `clear_objects` call. On a hard reset the model is rebuilt from XML and `_initialize_sim` clears the record. A model saved while objects are cleared would carry contype 0 for them, as it already carries their parked position.

**New behaviour and why it is real:**
- held objects stop turning in the fingers, and marginal grasps hold more often (Robotiq85 and Kinova3 21/60 → 28/60). A grasp whose friction suffices should hold; the creep was what let them go;
- a three-finger grasp no longer creeps into a better position while the fingers close (RobotiqThreeFinger 19/30 → 15/30). With rigid fingers and these friction coefficients, that is also what a real hand does;
- parked objects no longer collide with the floor, so nothing in the task changes.

## interactions
No earlier case has been approved: pjl/history.md (not included) has no round entries, and pjl/current.diff does not exist. So current.diff = fix.diff (cmp equal), and the only key measurement to check is this case's. With `--base pjl/fixes/cube_lifting-F01/current.diff` (runs/ret/key_current): 5.7 s → end 0.368°, hold 0.118°, cube_height_mm 100.00 (as is 24.54°, 14.65°, 99.74). The correction shows; nothing to fight.

## video
evidence/key.mp4: side-by-side as is | fixed, top camera, 5.0–13.85 s of seed 1. Both panels show the same diagonal grasp at 5.8 s. By 13.36 s the cube as is has turned about 24° toward the pads, while the fixed one has not moved. It was made from runs/final_s1, whose state hash (5f4a2a3f) is identical with the final fix (runs/ret/key_fixdiff, key_current), since part 2 is not reached in the scene. So it shows the final fix.
`$PY pjl/video.py pjl/cases/cube_lifting-R01/runs/as_is pjl/fixes/cube_lifting-F01/runs/final_s1 --out pjl/fixes/cube_lifting-F01/evidence/key.mp4 --cam top --t0 5.0 --t1 13.85 --labels "as is" "fixed"`

## balance
**Trades.**
- Part 1 is one automatic condition and one option change, against a global one-line change. The global change is simpler, but it would alter every contact everywhere, and with NoSlip it breaks coupled fingers (level). Part 1 is simpler than the NoSlip variant (no equality exclusion, no extra engine pass) and costs less. It leaves a residual creep (0.024 °/s in the case; largest on Kinova3 seed 0, 3.36° per hold).
- Part 2 is a second code path, in a second file, that the bug itself does not need. It is there because part 1's cost exceeded the hard run-time limit on full-length PickPlace episodes (+6.2 to +9.3 % measured), and more than half of that cost was spent on parked objects colliding with a floor far from the task. Removing those contacts is the smallest change that removes that cost. I tried and rejected:
  - lower impratio values (still +5.8 % at 300);
  - solver options;
  - parking the objects apart or at rest (they still collide);
  - gravity compensation (not compiled in).

  Part 2 also speeds up the uncorrected single-object environments (PickPlaceCan −2.7 %, NutAssemblyRound −2.9 %). It is self-contained and could be a separate PR, but then part 1 alone would exceed +5 % in PickPlace until it is merged, so they belong together.

**Each part and its measured need:**
- **The held condition** (the parameter rule's automatic condition): the option changes only where the bug occurs.
  - Robot bodies are excluded because the Inspire hand's own links otherwise counted as a held object (256/260 steps true in a run where nothing was grasped).
  - Static bodies are excluded because the table between two fingers is not a held object (Robotiq85 at 5 cm depth: 60 steps table on both sides vs 1 step holding; evidence/weld_check.txt).
  - Both finger sides are required: one-sided contact holds nothing.
- **`GRASP_IMPRATIO = 3e3`** (module constant, not a user option): chosen from evidence/impratio_sweep.md and the generality runs. Lower values neither fix as much nor cost less (cost).
- **Set before `super().step()` and restored in `finally`**: impratio enters R in step1, so it must be set before the substeps. Restoring it keeps `model.opt` and saved XML unchanged and makes every step without a held object bit-identical.
- **`max(model value, 3e3)`**: a model that already uses a larger impratio keeps it.
- **Lookup tables** built in `_setup_references`: `_object_held` takes 11.5 µs per env.step instead of 58 µs (runs/profile).
- **Part 2's restore** of contype/conaffinity at the next `clear_objects` call: needed because single_object_mode 1 picks a new active object at every reset, and a soft reset keeps the model. Without it, a previously parked object would fall through the bin. Checked over 6 soft resets (tests).
- **`self._cleared_contacts = None` in `_initialize_sim`**: forgets the record when a hard reset builds a new model, instead of holding on to geom ids of the old one.

No other flags or options. No test file is added (upstream practice, upstream_status). Evidence of the rejected NoSlip design (v5/v6) is kept in evidence/old_noslip_design/ (not included).

## pr_text
Fix held objects slowly turning in a closed gripper: raise MuJoCo impratio while an object is held

## What this does
Fixes a slow, steady slip of objects held in a closed, motionless gripper (🐛 Bug).

MuJoCo's soft contacts never stick exactly. A friction force needs a small slip velocity, so an object held under a steady tangential load creeps at a constant rate, well inside its friction cone. The creep speed is proportional to the softness of the friction constraints, which is the normal softness divided by `impratio`. MuJoCo documents this and recommends a large `impratio` to reduce it ([Softness and slip](https://mujoco.readthedocs.io/en/stable/overview.html#softness-and-slip); google-deepmind/mujoco#3328).

With robosuite's `impratio=20` the creep is large. In `Lift` with the Panda, a cube grasped 1 cm off its centre, lifted and held still turns at about 3°/s relative to the fingers: 15° over a 5 s hold. A real grasp that can hold the cube does not turn at all. Here the ratio of friction to normal force it needs (≈ 0.58) is far below the friction coefficient the finger contacts offer.

This PR:
1. raises `impratio` to 3e3 in `ManipulationEnv.step`, only for the steps in which a gripper holds an object, and restores the model's value after the step. "Holds" means that a movable body, not part of a robot, touches both the left and the right finger side of a gripper (from `important_geoms`).
2. takes objects cleared out of the task space (`MujocoEnv.clear_objects`, used by the single-object PickPlace and NutAssembly tasks) out of collision checking, until they are used again. Parked at (10, 10, 10), they fall onto the floor and keep colliding there for the whole episode. That already takes about a third of the constraint solver's time in `PickPlaceCan`, and four times more line-search work while `impratio` is raised. Without this, (1) would cost 6–9 % run time in full-length single-object PickPlace episodes. With it, those environments are as fast as before, and slightly faster when nothing is held.

So:
- simulation is bit-identical to before whenever nothing is held and nothing is cleared. This was checked on random-action runs of Lift, Stack, NutAssembly, PickPlace, Door, Wipe, ToolHang and the TwoArm environments, and on Lift with Sawyer, Jaco, Kinova3, IIWA, UR5e and Baxter;
- the global default stays `impratio=20`;
- it works for every gripper whose `important_geoms` are right, including equality-coupled ones (Robotiq140, RobotiqThreeFinger). MuJoCo's NoSlip, the other way to suppress slip, breaks equality-coupled fingers (google-deepmind/mujoco#2430) and costs about twice as much here.

Results of a scripted grasp-lift-hold, before → after. Rotation of the object relative to the gripper over a 5 s hold, median over seeds 0–9:
- Lift: Panda 8.0° → 0.07°, Rethink 4.5° → 0.05°, Robotiq85 10.0° → 1.9°, Sawyer 5.6° → 0.11°, Kinova3 13.2° → 0.65°, Robotiq140 8.3° → 0.16°
- Stack: 6.8° → 0.09°
- PickPlaceCan: 0.33° → 0.07°

Full 1000-step episodes held to the end: PickPlaceCan 6.6° → 0.9°, PickPlaceMilk 21.2° → 0.7°, Lift 41.5° → 0.05°.

Lift success with Robotiq85 grasps at slightly perturbed offsets goes from 21/60 to 28/60. Grasps whose friction cannot carry the load still slide, at the friction limit.

Changes the other way:
- The three-finger Robotiq gripper: lift success goes from 19/30 to 15/30. Its scripted grasps of the cube are marginal. Before, the cube crept deeper into the hand while the fingers closed; now it stays where the fingers first touch it.
- Two Robotiq85 grasps slide more than before. That gripper's passive finger links are coupled only by an overstretched soft tendon and interpenetrate by ~9 mm in these grasps. A change in that self-contact kicks a finger off the object. This is not changed here; it could be fixed by modelling the 2F-85 linkage as a closed chain, as the Robotiq140 model does.

Run time, full-length 1000-step episodes, median of 20 interleaved runs each, before → after: PickPlaceCan −0.2 %, PickPlaceMilk −3.9 %, Lift +0.2 %, Stack −1.2 %. With 10 runs each: NutAssemblyRound −2.9 %, Door (nothing held) +1.0 %. The scene in the issue: +0.7 %. Peak memory is unchanged.

Side note, not changed here: `BDGripper` and `XArm7Gripper` list `important_geoms` names that do not exist in their models, so they are not covered until those names are corrected.

## How it was tested
- `pytest` before and after: 261 passed, 1 failed, 58 skipped on both. The failure (GR1 needs `mink`) and 2 modules that cannot be imported (no `h5py`) come from the local environment and are the same before and after.
- The script below grasps the cube 1 cm off-centre, lifts it and holds it for 3 s. Before this PR the cube turns 14.90° relative to the gripper and the test fails; after it, the cube turns 0.027° and the test passes. The script also checks that `model.opt.impratio` is restored after every step.
- Scripted grasps before vs after with:
  - the Panda, Rethink, Robotiq85/140, RobotiqThreeFinger(+Dexterous), Jaco, XArm7, BD, Inspire, Fourier and Suction grippers;
  - the Sawyer, IIWA, Kinova3, Jaco and UR5e robots;
  - Lift, Stack, PickPlaceCan/Milk/Bread/Cereal and NutAssemblyRound.
  Runs where nothing is held give bit-identical trajectories.
- `PickPlace` with `single_object_mode=1, hard_reset=False`, 6 resets: each newly chosen object has its contacts back and rests in the bin; the cleared ones make no contacts.
- `black`, `isort` and `flake8` (CI settings) are clean on the changed files.

## How to checkout & try? (for the reviewer)
```bash
python test_grasp_hold.py   # the script below; fails on master, passes on this branch
```
```python
"""
Tests that an object held still in a closed gripper stays still relative to the gripper.

MuJoCo's soft contacts let a grasped object creep at a constant rate under a steady load (here gravity acting off the
grasp axis, since the cube is grasped off-center); ManipulationEnv raises MuJoCo's impratio while a grasp is held,
which removes this creep. The test lifts the cube with a scripted policy, holds it for 3 seconds, and checks that it
turns by less than one degree relative to the gripper, and that the model's own impratio is restored after each step.
"""

import numpy as np

import robosuite as suite


def _rotation_deg(R0, R1):
    return np.degrees(np.arccos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1)))


def test_grasp_hold():
    env = suite.make(
        "Lift",
        robots="Panda",
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        seed=0,
    )
    env.reset()
    data = env.sim.data
    model_impratio = env.sim.model.opt.impratio
    site = env.robots[0].eef_site_id["right"]
    cube = env.sim.model.body_name2id(env.cube.root_body)
    cube_pos = np.array(data.body_xpos[cube])

    # grasp 1 cm off the cube's center, perpendicular to the closing direction of the fingers
    geoms = env.robots[0].gripper["right"].important_geoms
    left, right = (env.sim.model.geom_name2id(geoms[k][0]) for k in ("left_fingerpad", "right_fingerpad"))
    closing = data.geom_xpos[right] - data.geom_xpos[left]
    offset = 0.01 * np.array([-closing[1], closing[0]]) / np.linalg.norm(closing[:2])
    target = np.r_[cube_pos[:2] + offset, cube_pos[2]]

    def move(goal, grip, seconds):
        for _ in range(int(seconds * env.control_freq)):
            action = np.zeros(env.action_dim)
            action[:3] = np.clip((goal - data.site_xpos[site]) * 20.0, -1, 1)
            action[-1] = grip
            env.step(action)
            assert env.sim.model.opt.impratio == model_impratio

    move(target + [0, 0, 0.1], -1, 2.0)
    move(target, -1, 2.0)
    move(target, 1, 1.5)
    move(target + [0, 0, 0.15], 1, 2.5)
    assert data.body_xpos[cube][2] - cube_pos[2] > 0.1, "cube was not lifted"

    R0 = data.site_xmat[site].reshape(3, 3).T @ data.body_xmat[cube].reshape(3, 3)
    move(target + [0, 0, 0.15], 1, 3.0)
    R1 = data.site_xmat[site].reshape(3, 3).T @ data.body_xmat[cube].reshape(3, 3)
    rotation = _rotation_deg(R0, R1)
    print("held cube rotation relative to the gripper over 3 s: {:.3f} deg".format(rotation))
    assert rotation < 1.0, "held cube turned by {:.2f} deg relative to the gripper".format(rotation)
    env.close()


if __name__ == "__main__":
    test_grasp_hold()
    print("Grasp hold test passed!")
```


## review_answers
1 | Redesigned. Profiling showed that part 1's extra time in full-length PickPlace episodes was mostly spent on the three objects that `clear_objects` parks on the floor: they keep colliding, and their line search grows 4× while impratio is raised. Smaller GRASP_IMPRATIO values do not fit (300: +5.8 %, 1e3: +8.7 %, 3e3: +6.2 %, 1000 steps, n = 10). Added part 2 (cleared objects make no contacts; commit 22c130f8) and re-measured at the default horizon (1000 steps), full-length held episodes, 20 interleaved runs per side (batch t6). The final fix vs as is, process_s medians (paired): PickPlaceCan −0.2 % (+0.6 %), PickPlaceMilk −3.9 % (−2.8 %), Lift +0.2 % (+0.2 %), Stack −1.2 % (−1.0 %). Active phase, hold_s: +0.3 %, −1.2 %, −0.3 %, −1.2 %. Further results with 10 runs per side: NutAssemblyRound −2.9 %, Door +1.0 %; the scene, 30 runs: +0.7 %. Part 1's own cost once parked objects make no contacts: +3.3 % (paired +4.0 %, n = 15, t3). Part 1 alone, active phase: +13.7 % (t3). The 260-step claims in ## cost and the PR text are replaced by these numbers | evidence/cost_return.md; runs/ret/t1–t6, t6_table.md, runs/ret/scene; ## cost; ## level; ## balance
2 | Traced with contact-level logging at every env.step and every substep, and replayed the onset substep from the saved state. The cube creeps inside the cone (use ≤ 0.52, slip 0.004 mm/s) until, in one 2 ms substep (11.670 → 11.672 s), its contact forces collapse (9.75 → 0.54 N) at unchanged contact points and penetrations, and the passive finger joints are kicked (−6.2 rad/s). The replay gives the same result with tolerance 1e-15, 1000 iterations, without warmstart, and with impratio 20, so it is neither a solver artefact nor the impratio change. The trigger is the Robotiq85 model's linkage: its inner finger and knuckle interpenetrate by 9.07 mm (141 N), coupled only by an overstretched soft tendon (length 1.85–2.05, range ±1). At 11.670 s that self-contact gains two points and kicks the finger off the cube. After that, the slide is at the friction limit. The fix reaches this through a differently formed grasp (inner finger −0.48 vs −0.38 rad; self-penetration 9.1 vs 0.63 mm as is). Same at −0.1 mm (onset 10.55 s) | evidence/slide_onset/README.md, r85_s5_F.json, r85_s5_replay_11670.json, r85_s5_replay_11.668/11.670.json, r85m_s5_*.json; scripts/slide_onset.py, snap_replay.py; ## generality "Where the fix does worse"
