# Fix open_mixer-F01

## case
open_mixer-R01: the release button of a stand mixer has no effect, so a closed head lifts without it. One part, no merged parts.
The human's base decision: BASE yes. The demo's idea is kept (a joint equality on the head, on while the head is closed and the button is not pressed). Changed: it is in RoboCasa's mixer class, not in robosuite;
it is switched where RoboCasa already updates its fixtures; "closed" is the benchmark's own test (1 % of the range); the class limit between button and lever is 20 mm instead of 10 mm; `solimp` was dropped as not needed.
Small corrections made in the case's `explanation.html` (the three `minor:` lines of `ruling.md`; views checked with `render.py`): Figure 1(a) says dθ/dt and d²θ/dt² instead of dots; Figure 2 marks "push starts" at 3.05 s; "A real push button returns by itself" cites [S2], and [E5, E7] stay with the sentence before it.

## level
Cause: RoboCasa's `StandMixer` reads the button into `_button_head_lock`, which nothing uses, and no model file couples button and head. It lives in RoboCasa's fixture class.
- engine | nothing to change: MuJoCo offers what is needed and documents it: `mjData.eq_active` "is user-settable at runtime", and a joint equality without `joint2` fixes the joint to a constant (https://mujoco.readthedocs.io/en/stable/XMLreference.html, equality) | not chosen: no engine bug.
- simulator core, robosuite | `Task.merge_objects` merges only assets and bodies of an object, so an equality of a fixture is lost. Merging it there would be possible, but no object of robosuite needs it, and the fix would then wait for two repositories | not chosen; three lines in RoboCasa's `Kitchen._setup_model` do it for every fixture.
- model files | a pin as an `<equality>` in the 20 files | not possible in a pull request (the files come with the asset download and are git-ignored), and not enough: something must still switch the pin with the button. A passive coupling (a tendon limit between button and head) was considered and not built: by its equation it would pull an open head shut as soon as the button is let go.
- fixture class, RoboCasa (chosen) | `StandMixer` adds the pin when it loads the model and switches it in `update_state` | here the button is read already, and `reset`, every control step and all replay scripts call `update_state`.
- special case | a check in the `OpenStandMixerHead` task | not chosen: the other mixer tasks would keep the bug.

## patch
Branch `pjl/open_mixer-F01` in `pjl/fixes/runs/robocasa` (companion repository), commit a52a93d539b44ebea35de19f0f45381618d7c500, based on the pinned commit 8471065f52d088a0070d310c0d6ed599d099089e, which is the upstream head.
This machine has no git identity: author and committer are placeholders ("placeholder"), to be set before anything is pushed. The patch is `send.diff`:
```diff
diff --git a/robocasa/environments/kitchen/kitchen.py b/robocasa/environments/kitchen/kitchen.py
index f7f5093..421a5fc 100644
--- a/robocasa/environments/kitchen/kitchen.py
+++ b/robocasa/environments/kitchen/kitchen.py
@@ -639,6 +639,9 @@ class Kitchen(ManipulationEnv, metaclass=KitchenEnvMeta):
             enable_multiccd=True,
             enable_sleeping_islands=False,
         )
+        # the task merges only the bodies and assets of its objects (walls and floors have no equality)
+        for fixtr in self.fixtures.values():
+            self.model.equality.extend(getattr(fixtr, "equality", []))
 
     def _load_model(self, attempt_num=1):
         """
diff --git a/robocasa/models/fixtures/stand_mixer.py b/robocasa/models/fixtures/stand_mixer.py
index 3c5756d..3b03582 100644
--- a/robocasa/models/fixtures/stand_mixer.py
+++ b/robocasa/models/fixtures/stand_mixer.py
@@ -1,5 +1,10 @@
-from robocasa.models.fixtures import Fixture
+import xml.etree.ElementTree as ET
+
+import mujoco
 import numpy as np
+from robosuite.utils.mjcf_utils import find_elements
+
+from robocasa.models.fixtures import Fixture
 
 
 class StandMixer(Fixture):
@@ -32,6 +37,27 @@ class StandMixer(Fixture):
             "knob_speed": f"{prefix}knob_speed_joint",
             "head": f"{prefix}head_joint",
         }
+        self._head_lock_name = f"{prefix}head_lock"
+        self._add_head_lock()
+
+    def _add_head_lock(self):
+        """
+        Adds the pin that holds the closed head of a mixer with a push button until the button is pressed.
+        A lever (a hinge, or a slide of several cm) stays where it is put, so mixers with a lever get no pin.
+        """
+        btn = self._joint_names["button_head_lock"]
+        elem = find_elements(self.worldbody, tags="joint", attribs={"name": btn})
+        if elem.get("type") != "slide" or self._joint_infos[btn]["range"][1] > 0.02:
+            return
+        # holds the head joint at 0 when update_state switches it on; with the default solref a robot can tear it loose
+        ET.SubElement(
+            self.equality,
+            "joint",
+            name=self._head_lock_name,
+            joint1=self._joint_names["head"],
+            active="false",
+            solref="0.004 1",
+        )
 
     def _get_joint_prefix(self):
         return f"{self.naming_prefix}"
@@ -71,17 +97,17 @@ class StandMixer(Fixture):
             max=self._head_value,
             joint_names=[jn],
         )
+        self.update_state(env)  # a locked head would be pulled shut again
 
     def update_state(self, env):
         """
         Update the state of the stand mixer
         """
-        # read power button
+        # read the button that releases the head
         btn = self._joint_names["button_head_lock"]
         if btn in env.sim.model.joint_names:
             pos = self.get_joint_state(env, [btn])[btn]
-            if pos > 0.75:
-                self._button_head_lock = True
+            self._button_head_lock = pos > 0.5
 
         # sync positions back into internal values
         mapping = {
@@ -93,6 +119,15 @@ class StandMixer(Fixture):
             if jn in env.sim.model.joint_names:
                 setattr(self, attr, self.get_joint_state(env, [jn])[jn])
 
+        # the pin holds the head while it is closed and the button is not pressed
+        lock_id = mujoco.mj_name2id(
+            env.sim.model._model, mujoco.mjtObj.mjOBJ_EQUALITY, self._head_lock_name
+        )
+        if lock_id >= 0:  # models recorded before the pin was added do not have it
+            env.sim.data.eq_active[lock_id] = (
+                self._head_value < 0.01 and not self._button_head_lock
+            )
+
     def check_item_in_bowl(self, env, obj_name, partial_check=False):
         """
         Check if an object is in the bowl of the stand mixer.
```

## stand_in
`fix.diff` puts the same into robosuite: `MjSim.from_xml_string` adds the same equality to the same mixers, and `MujocoEnv.update_state`, which RoboCasa's `update_state` calls, switches it by the same two tests.
- Equal state hashes, real fix (`$PJL_VERSION=runs/version_fix.json`) against `fix.diff`: 20 of 20 seeds of the case (target 20-29, pretrain 35-44; `scripts/checks.sh`, `runs/checks/eq/*/run.json` against `runs/flips_case/`), also with log (seed 26), 20 of 20 runs in ten other environments (`evidence/environments.md`), and 6 of 6 in `NavigateKitchen` (`evidence/navigate.md`).
- Compiled models of seed 26, value by value (`scripts/compare_models.py`, `evidence/compare_models.txt`): of 488 arrays and sizes only the asset file paths (`paths`, `nbuffer`, `npaths`, `mesh_pathadr`, `tex_pathadr`; the exports lie in different folders) and `geom_rgba` (some counter colours are random in every process, `SCENE.md (not included)`) differ; one equality in both.
- Where they differ: (1) a model recorded before the fix gets a pin from the stand-in, but none from the real fix (`stand_mixer.py` finds no pin and does nothing); a model recorded with the pin would get a second one from the stand-in. (2) `set_head_pos` in mid-episode releases the pin at once only in the real fix. Neither happens in the scene; both paths were tested on the real fix (`## correctness`).

## upstream_status
Upstream heads on 2026-12-30: robocasa 8471065f52d0 and robosuite 5ce6643f3092, both the pinned commits (`$UPSTREAM`: not moved). The bug is still there.
Related issues or pull requests: none found. Searched robocasa's issues and pull requests (GitHub search API) for "mixer", "latch", "lock", "button": only pull request 251 mentions the mixer (its knob), 240/241 are about the coffee machine's button.
Files changed by each of the 20 open pull requests (`git diff --name-only`): none touches `stand_mixer.py`; five touch `kitchen.py`. None corrects this part, so no tests were run on merged code. No fix of this workspace is sent and unmerged.
- open PR https://github.com/robocasa/robocasa/pull/226 | kitchen.py | merges cleanly | not needed: another part
- open PR https://github.com/robocasa/robocasa/pull/206 | kitchen.py | merges cleanly | not needed: another part
- open PR https://github.com/robocasa/robocasa/pull/207 | kitchen.py | merges cleanly | not needed: another part
- open PR https://github.com/robocasa/robocasa/pull/208 | kitchen.py | merges cleanly | not needed: another part
- open PR https://github.com/robocasa/robocasa/pull/212 | kitchen.py | no conflict in the files of this fix; it conflicts with main itself in README.md, setup.py, eval_utils.py, with or without this fix | not needed: another part

## tests
`PYTHONPATH=<robosuite export> python3 pjl/suite.py --repo pjl/fixes/runs/robocasa --rev pjl/open_mixer-F01 --against 8471065f52d0 --py $PY --split file --jobs 2 --idle-min 3 --fresh`: 1 passed, 5 failed, 2 errors on both versions; no test changed. (Without `PYTHONPATH` no test can be imported.)
That checkout has no downloaded assets. So four of the test files (`test_novel_instruction`, `test_env_determinism`, `test_layouts`, `test_fixtures`) were also run with `pytest` in the two exports that have them: 2 passed, 2 failed on both versions, the same tests (`runs/ptest/`).
Not run with assets: the upstream scripts that render every task or need datasets (`test_tasks_validity`, `test_dataset_playback`, `test_env_speed`, ...). In their place: eleven environments without rendering (`## generality`).
Style: `black` 22.10.0 (upstream's pre-commit hook) leaves both files unchanged. No test added: upstream has no unit tests of fixtures and its own fixes add none.

## generality
**Where it occurs.** Every closed mixer with a push button: 20 of the 25 models. The other five (009, 010, 020, 023, 028) have a lever, which stays where it is put. Condition, evaluated when the model is loaded: the button joint is a slide of at most 20 mm. Travel at the size used: buttons 0.8 to 8 mm, the lever that slides 72 mm; the other levers are hinges (case, `scaled_travel.json`).
**All 25 models** (`scripts/bare_all.sh`, `evidence/bare_lock.md`): 20 get the pin and hold the closed head within 0.081 deg while the torque rises to 100 N m; all 20 open with the button held at 5 N; the 5 levers get no pin and open as before.
**Tasks with a mixer** (`scripts/checks.sh`, `evidence/environments.md`; two seeds, 100 control steps of random actions): `OpenStandMixerHead` starts closed, pin on. `CloseStandMixerHead`, `PickPlaceCounterToStandMixer`, `MixCakeFrosting`, `MakeCheesecakeFilling` start open: pin off, and the runs are bit-identical to those without the fix. The pin comes on when the head is closed (`## correctness`).
**`NavigateKitchen`** also has a mixer, with the head closed; it can be the place to drive to or from, but the task never asks to move the head (`scripts/navigate.sh`, `evidence/navigate.md`; six seeds, 100 control steps of random actions that also drive the base). Five seeds have a push button: pin on. The head stays shut (at most 0.00005 of its range, 0.0005 to 0.0007 without the fix), all states are finite, no solver warnings, stand-in and real fix bit-identical.
These five runs are not bit-identical to those without the fix. The largest difference in a base joint is 3.0e-4 (seed 0; 1.2e-4 within the first 60 steps), 1.0e-6 (seed 4) and below 1e-14, 1e-14 and 1e-13 (seeds 1, 2, 5); in any robot joint 0.011 rad (seed 0, an arm joint), otherwise below 5e-6. In seeds 0 and 4 the difference starts at rounding level (below 1e-15) and grows during the run. Seed 3 has a lever: bit-identical.
These six are all the tasks with a mixer: found with `grep -rn stand_mixer` over `robocasa/environments`; the kitchen layouts have the mixer disabled, and a task must enable it.
**Where it does not occur**: bit-identical in the 7 lever runs of the case's seeds (equal to the baseline hashes), and in `OpenDrawer`, `OpenElectricKettleLid`, `TurnOnSinkFaucet`, `Lift` and `Door`.
**Similar parts**: the only other joint with "lock" in its name is `button_lock_joint` in 11 dishwashers, for which RoboCasa's dishwasher code has no use; its geometry was not examined. The kettle's lid button already opens its lid (`electric_kettle.py`).

## cost
`python3 pjl/cost.py --out runs/cost --fix fix.diff --env ...` (full call: `runs/cost.sh`), alone on the machine: **pass: run time +0.0 % (98 % interval -4.2 to +3.0 %, limit 5 %) over 5 environments, 40 runs**. Peak memory is the same in every environment. Nothing stayed open.
| environment | pin | pairs | difference | MB without / with |
|---|---|---|---|---|
| scene | on in 3 of 4 pairs; seed 0 is a lever (StandMixer009) | 4 | +1.9 % | 2113 / 2113 |
| OpenStandMixerHead | on in 3 of 4 pairs; seed 3 is a lever (StandMixer020) | 4 | +1.0 % | 2278 / 2278 |
| CloseStandMixerHead | there, off, in 3 of 4 pairs; seed 3 is a lever (StandMixer020) | 4 | -4.2 % | 2277 / 2277 |
| OpenDrawer | none | 4 | -1.9 % | 2245 / 2245 |
| Lift | none | 4 | +0.4 % | 859 / 859 |

The `with` side is the real fix, not the stand-in. Only the stepping is timed. The scene is timed over 120 control steps (`scripts/scene_fixed.py`): with `$RUN`, `cost.py` refuses, because a robot that pushes on a locked head waits and its episode is longer (4350 instead of 2850 physics steps). The single differences are within noise (four pairs each; `OpenDrawer` and `Lift` do the same work on both sides, and so do the lever pairs, with equal state hashes). `NavigateKitchen` was not in this run; the Reviewer's own `cost.py` run has it, and passes (`fix_review.md`, F2).

## correctness
**Key measurement** (seed 26, `evidence/measure.json`, made with the case's `measure.py`): head at most 90.6 deg as is, 0.035 deg with the fix, against up to 47 N m from the hand; the pin carries up to 44 N m. With the button held at 5 N the head opens to 90.6 deg, at the same time as before (5.6 s).
**Flips**: on the case's seeds 13 of 20 results change (13 success to failure, 0 failure to success), harmless 0 of 40; on the Judge's seeds 13 of 20 (13 success to failure, 0 failure to success), harmless 0 of 40 (`evidence/flips_case.md`, `flips_judge.md`; the as-is and harmless runs come from the cache). The unchanged runs are the lever models. With the button held, 0 of 7 fail (`evidence/controls.md`).
**Physics.** The pin takes up what the hand adds, as in step 3 of the explanation. Real pins are released by a button that is pressed [case S1, S2, S3]; the strength of a real pin has no source, so none is modelled.
**Every transition** (`scripts/transitions.py`, `evidence/environments.md`; 7 mixers, 012 at 5, 10 and 50 Hz): reset with the head open: stays open; closed: pin on, task success; let go: stays shut; lifted with 40 N m: shut; button pressed: pin off, head stays down; pressed and lifted: opens; recorded with the pin and restored open: stays open; recorded without the pin: no pin, opens as recorded. Levers open at every lift. The pin follows the button at the control rate, so with a delay of at most one control step.
**`set_head_pos` in mid-episode** (`scripts/set_pos.py`, `evidence/set_pos.json`, run on two commits of the branch). Commit 54aa82d (work in progress, the same `stand_mixer.py` without the call of `update_state` in `set_head_pos`): a pinned head is back at 0.07 % after one control step, and stays at 100 % only if the caller runs `update_state` itself. Final commit a52a93d: it stays at 100 % both ways. Hence the call at the end of `set_head_pos`.
**Side effects**: no solver warnings, all states finite in the ten environments and in `NavigateKitchen`. `_button_head_lock` now follows the button; before it was set once and never cleared; nothing else reads it.
**Remaining, not changed**: in 15 of the 20 models the button stays in after a press of 0.2 s, because the downloaded files give it more friction (1 N) than spring; there one press is enough, whereas a real button must be held [S1, S3]. In 004, 006, 011, 017 and 026 it returns and the pin holds again. This was so before the fix, and no source for the springs was found. The lever models start unlocked, as before.

## interactions
No fix was approved before (`pjl/history.md (not included)` is empty; `base.diff` is empty). With `--base current.diff`, seed 26 gives the same state hash as `--diff fix.diff` and as the real fix: head at most 0.035 deg.

## video
`evidence/key.mp4` (1280x480, 3.64 s, 0.15 MB), as is | fixed, seed 26, side camera, 2.6 to 6.2 s, real speed, as the case's:
`$VIDEO pjl/cases/open_mixer-R01/runs/as_is pjl/fixes/open_mixer-F01/runs/sd26 --out pjl/fixes/open_mixer-F01/evidence/key.mp4 --cam side --t0 2.6 --t1 6.2 --slow 1 --fps 25 --labels "as is" "fixed"` (`sd26`: `$RUN --seed 26 --base none --diff fix.diff`, same state hash as the real fix).

## balance
One rule for all mixers instead of a list of models; no option and no user setting. Each piece and its measured need:
- `solref="0.004 1"` (twice the time step, the stiffest MuJoCo allows): with the default, 10 of 20 heads tear loose between 47 and 98 N m; the case measured up to 70 N m from the hand. `solimp` alone also held but gave up to 0.39 deg; both together 0.016 deg; `solref` alone 0.08 deg is enough.
- button test at 0.5 instead of upstream's unused 0.75: at 5 N the buttons of 004 and 017 reach only 0.53 and 0.68, because they press into the housing. At 0.75 these two could not be opened with 5 N.
- slide of at most 20 mm: keeps the 5 lever models as they are.
- `active="false"` in the model: a head that a task opens during the reset is not pulled shut before the first `update_state`.
- the check for a missing pin: levers, and models recorded before the fix.
- `getattr` in `kitchen.py`: walls and floors are generated and have no `equality`.
**Only the closed position is locked.** Real mixers of this kind also lock the raised head: in US5782558 the pin engages "another recess 95 in the housing of the mixer head 12", "thereby locking the head 12 in the upright position"; Oster: "The head will lock into this tilt position (2). To lower the mixing head, press the tilt release button".
With the fix a raised head still comes down without the button (transition 2: 8 N m, button free). This concerns the three tasks that need the head closed at the end, `CloseStandMixerHead`, `MixCakeFrosting` and `MakeCheesecakeFilling`; in `PickPlaceCounterToStandMixer` the head starts raised and need not be moved, but a push can still lower it.
Left out because the accepted case, its key measurement and both flip tests are about the closed head only: a second lock would change what those tasks ask of the robot, and its effect on them has not been measured. It is a possible later change of its own.
Traded away: the exact travel at which a real pin lets go, the strength of the pin, and the state of a lever are not modelled, for want of a source.

## pr_text
Lock the closed head of push-button stand mixers until the button is pressed

**Problem.** The stand mixers have a head lock button, and `StandMixer.update_state` reads it into `_button_head_lock`, but nothing uses that value and no model couples the button to the head. A closed head simply lifts. On real tilt-head mixers with such a button, a pin holds the head until the button is pressed ([Smeg manual, 3.2](https://www.williams-sonoma.com/netstorage/pdf/SMEG-Stand-Mixer-SMF02-SMF03-SMF13-UL-FULL-REV.C-13-914778546-December-2018.pdf): "Hold down the button and raise the head"; [Oster](https://caraudio.manualsonline.com/manuals/mfg/oster/fpstsm5101.html?p=4); [US5782558](https://patents.google.com/patent/US5782558)). A policy trained on `OpenStandMixerHead` learns to lift without pressing.

**Change.**
- `StandMixer` adds a joint equality that holds the head at 0. `update_state` switches it on while the head is closed (below 1 % of its range, as in `CloseStandMixerHead`) and the button is not pressed (below half its travel).
- Only the 20 models with a push button get it. The five with a lever (009, 010, 020, 023, 028) are unchanged, because a lever stays where it is put.
- `Kitchen` merges the equality constraints of its fixtures, which `ManipulationTask` leaves out.
- `_button_head_lock` now follows the button; before, it was set once and never cleared.

**Effect** (MuJoCo 3.3.1)
- All 20 models hold the closed head within 0.1° up to 100 N m, and open with the button held at 5 N.
- `OpenStandMixerHead`, following your published human demonstrations with a closed-loop controller: 13 of 20 episodes change, all from success to failure, none the other way. On 20 other seeds, tested separately: again 13 of 20, all from success to failure. (With a first version of this change: 18 of 26 when six more seeds are included, all from success to failure.) Changing the hinge friction by 5 % changes none of 40 runs in each test. The episodes that still succeed are those with a lever model. With the button held in, 7 of 7 open.
- `NavigateKitchen` also loads a mixer with the head closed, and never asks to move the head. With a push-button model the lock is on, so runs are no longer bit-identical: with the same random actions for 100 control steps, the base joints differ by at most 3e-4 (m or rad) and the arm joints by at most 0.011 rad in five such seeds (four of the five: below 5e-6 in every robot joint). The head stays shut. A sixth seed, with a lever model, is bit-identical.
- `CloseStandMixerHead`, `PickPlaceCounterToStandMixer`, `MixCakeFrosting` and `MakeCheesecakeFilling` start with the head open: runs of 100 control steps with random actions, in which the head stays open, are bit-identical. So are tasks without a mixer (`OpenDrawer`, `OpenElectricKettleLid`, `TurnOnSinkFaucet`, `Lift`, `Door`).
- Run time: +0.0 % (98 % interval -4.2 to +3.0 %, five environments); same peak memory.
- `test_novel_instruction`, `test_env_determinism`, `test_layouts` and `test_fixtures` give the same results as on main (two tests in them fail on both). I did not run the tests that render every task or need the datasets.

**Please note**
- **Only the closed position is locked.** Real mixers of this kind also lock the raised head, and the button must be pressed to lower it (US5782558: a second recess locks the head "in the upright position"; Oster: "To lower the mixing head, press the tilt release button"). Here a raised head still comes down without the button, so `CloseStandMixerHead`, `MixCakeFrosting` and `MakeCheesecakeFilling`, which need the head closed at the end, keep that part of the behaviour. I left it out because I only tested the effect of the closed lock on task results; a lock for the raised head would change those three tasks and should be tested separately.
- **The published demonstrations of `OpenStandMixerHead` no longer fit the push-button models.** In the 611 episodes I checked, none presses the button. A model file recorded before this change has no pin, so replaying it is not affected (tested with such a model file, not with the demonstrations themselves). New rollouts need the button, so this task would need new demonstrations and becomes harder. If you left the lock out on purpose, please say so.
- On 15 of the 20 models the button stays in after it is let go, because the asset files give it more friction than spring. One press is then enough, while a real button has to be held. I left the assets as they are.

## review_answers
1 | Not modelled; stated that only the closed position is locked, that real mixers also lock the raised head, which tasks that concerns and why it is left out | `## balance`; `## pr_text`, first point of "Please note"
2 | Own runs of `NavigateKitchen`, six seeds, without the fix, with the stand-in and with the real fix; added to the survey and to the "Effect" list | `evidence/navigate.md`, `scripts/navigate.sh`; `## generality`, `## pr_text`
3 | (a) Cost table corrected: 3 of 4 pairs have the pin in the scene and in both mixer tasks; (b) the old row "without_sync" was made with commit 54aa82d (re-run: identical file); `evidence/set_pos.json` now holds that commit and the final one | `## cost`; `## correctness`, `evidence/set_pos.json`
