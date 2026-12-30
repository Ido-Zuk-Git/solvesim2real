# Fix table_wipe-F01

## case
table_wipe-R01.
- P1 | table sliding friction 0.03, the value that acts | kept
- P2 | pad sliding friction 0.001 | dropped by the case (it never acts while the table's value is larger); left as it is

BASE no: the human ruled out 0.95 and asked for a justified value of about 0.2 to 0.4. `demo.diff` is not used. The value here is 0.22, chosen from sources and not from flip results (`## correctness`).
`## explanation_check` of `ruling.md` has no `minor:` lines, so the case's page is unchanged.

## level
Cause: the number that describes the whiteboard surface, `DEFAULT_WIPE_CONFIG["table_friction"]`, is too low. It lives in the defaults of the one environment that models a whiteboard.
- engine | change how MuJoCo combines two friction values | not chosen: the element-wise maximum at equal priority is documented (https://mujoco.readthedocs.io/en/3.9.0/modeling.html, "Contact parameters"), so it is not an engine bug
- simulator core | change `TableArena`'s default | not chosen: it is 1 and serves the other tables; `Wipe` passes its own value
- model defaults, pad | give the pad geoms 0.22 | not chosen: by the maximum rule the pad would then overrule any lower `table_friction` that a user sets, so that option would stop working below 0.22
- model defaults, whiteboard | the table's value in `DEFAULT_WIPE_CONFIG`, and the same in the class default of `WipeArena` (0.01) | **chosen**: it is where the wrong number is, and the user's option keeps working
- special case | none needed

Parameter rule: it applies without the user setting anything, and only to `Wipe`'s whiteboard. No default shared with another environment changes.

## patch
Branch `pjl/table_wipe-F01` in `pjl/fixes/runs/upstream`, commit 01dd5eefd4a20a17081dbc0c842c0a20f4aee11f, based on the pinned commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c (the upstream head). The author is this machine's git identity.
```diff
--- a/robosuite/environments/manipulation/wipe.py
+++ b/robosuite/environments/manipulation/wipe.py
@@ -21,7 +21,7 @@ DEFAULT_WIPE_CONFIG = {
-    "table_friction": [0.03, 0.005, 0.0001],  # Friction parameters for the table
+    "table_friction": [0.22, 0.005, 0.0001],  # Friction parameters for the table (sliding: dry felt on steel)
--- a/robosuite/models/arenas/wipe_arena.py
+++ b/robosuite/models/arenas/wipe_arena.py
@@ -24,7 +24,7 @@ class WipeArena(TableArena):
-        table_friction=(0.01, 0.005, 0.0001),
+        table_friction=(0.22, 0.005, 0.0001),
```
Torsional and rolling friction are unchanged.

## upstream_status
Upstream head at fix time: the pinned commit (`sim/tools/upstream`: `"moved": false`; the fetched head is the same). No issue or pull request about this friction was found (searched "wipe friction", "table_friction", "wiping"; file lists of all 93 open pull requests).
- open PR https://github.com/ARISE-Initiative/robosuite/pull/822 | wipe.py | merges cleanly | it corrects another part (sparse rewards); its new test passes on the merged code
- open PR https://github.com/ARISE-Initiative/robosuite/pull/786 | wipe.py | merges cleanly | not needed: it adds a constructor argument
- open PR https://github.com/ARISE-Initiative/robosuite/pull/867 | none (it changes `wiping_gripper.py`) | merges cleanly | not needed: its pad edit acts only from MuJoCo 4.1 (ruling.md, judge's notes)
- open PR https://github.com/ARISE-Initiative/robosuite/pull/878 | none (the Panda's inertia) | merges cleanly | not needed; the flip test was repeated on top of it

No fix of this workspace is sent and unmerged.

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/table_wipe-F01 --against 5ce6643f3092639d08f7b0f90ed1c6a84f50552c --py $PY --jobs 4`: before and after 258 passed, 61 skipped, 1 failed, 2 errors; `"changed": []`.
On both sides the failure is `test_basic_controller_predefined_robots[None-GR1FixedLowerBody]` (the controller that needs `mink` is not loaded), and `test_action_playback.py` and `test_camera_transforms.py` do not import (`h5py` is missing), so those two files were not tested.

Style, on the two changed files: black 22.10.0 "2 files would be left unchanged"; isort 5.13.2 passes (versions of `.pre-commit-config.yaml`; click held below 8.1 for this old black).
No new test: a test would only repeat the constant, and upstream removed a standalone `Wipe` test in review (commit 4abac286).

## generality
Search: `grep` for `table_friction`, `WipeArena`, `WipingGripper`, `wiping_gripper`, `WIPE_CONFIG` over the repository. `WipeArena` is built only by `Wipe`, and `Wipe` accepts no other gripper. No other place models a whiteboard.
`python3 pjl/fixes/table_wipe-F01/scripts/sweep.py <export without> <export with> $PY OUT.md RUNDIR` (`evidence/sweep.md`; 100 control steps, one seed):
- where the bug occurs: `Wipe` with Panda, Sawyer, IIWA, UR5e, Kinova3 and Jaco, pad pressed and moved: friction of every pad/table contact 0.03 before, 0.22 with the fix, on all six. `WipeArena()` built directly: 0.01 before, 0.22 after.
- where the user sets the friction (`task_config`, 0.1): 0.1 on both sides, trajectory bit-identical
- where it does not occur: 17 other environments, each with Panda and Sawyer: 34 of 34 trajectories bit-identical. `Lift` with the wiping pad as gripper is also identical, but the pad did not reach the table in that run.

## cost
```bash
F=pjl/fixes/table_wipe-F01; X=$PWD/sim/.exports/robosuite-5ce6643f3092-pinned; PY=sim/env-5ce6643f3092/bin/python
S="$F/scripts/side.sh $X-nodiff $X-6d332f7da5f355a1 {side} $PY --steps 200 --seed {seed} --out {out}"
python3 pjl/cost.py --out $F/runs/cost --fix $F/fix.diff --env "scene=sim/tools/run.py --variant full_length --no-log --base pjl/cases/table_wipe-R01/base.diff --seed {seed} --out {out} {fix}" --env "Wipe_UR5e_press=$S --env Wipe --robots UR5e --mode press" --env "Lift_Panda=$S --env Lift --robots Panda" --env "TwoArmPegInHole_Sawyer=$S --env TwoArmPegInHole --robots Sawyer,Sawyer"
```
pass: run time -2.0 % (98 % interval -7.7 to +4.5 %, limit 5 %) over 4 environments, 48 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 15 | 2.77 | 2.77 | +1.2 % | 734 | 738 |
| Wipe_UR5e_press | 3 | 0.89 | 0.74 | -2.0 % | 708 | 705 |
| Lift_Panda | 3 | 0.50 | 0.46 | -3.2 % | 794 | 829 |
| TwoArmPegInHole_Sawyer | 3 | 0.78 | 0.78 | +0.0 % | 1081 | 1075 |

The bug occurs in the first two environments and not in the last two. No environment stayed `open`. The tool stopped after 3 pairs in three of them, so their own rows are rough. The fix adds no computation. The memory differences go both ways; the largest, `Lift`, is in an environment whose trajectories are bit-identical with and without the fix, so it is noise.

## correctness
**The value.** No verified measurement of an eraser on a whiteboard was found, in the case or in a new search. 0.22 is a tabulated value for a common eraser material on a hard surface:
- dry felt on cast iron or steel 0.22 (https://www.roymech.co.uk/Useful_Tables/Drive/Brake_Clutch_mat.html, read; the page calls its values "very general in nature")
- felt on wood 0.22 kinetic, 0.29 static (https://physics.info/friction/, read)
- 0.21, a whiteboard-erasing robot (S10 of the case; contact pair not stated)
- 0.39, an eraser, 4.5 N at 11.5 N (S5; known from a search excerpt only: the file returns 404)

0.22 is the one with a readable source and a named material pair, and it is at the low, cautious end of the human's range. Whiteboards are melamine, enamel or glass, not bare steel, so this is a stand-in and the PR text says so.

**Key measurement** (seed 2, `measure.py`, `evidence/forces_fixed.json`): while wiping, friction/press 0.22 (0.03 as is), press 12.8 N, friction 2.82 N (0.40 N as is), pad speed 5.8 mm/s, 31 marks left at 25 s (as is: all wiped at 18.5 s). The pad slides more slowly; it does not stick.

**Flip tests with the fix** (`scripts/flips.sh`; as is and harmless runs came from kept runs of earlier roles):

| test | result |
|---|---|
| the case's seeds (`evidence/flips.md`) | 8 of 20 results change (8 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips |
| 20 seeds of the last third (`evidence/flips_last.md`) | 8 of 20 results change (8 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips |
| on top of pull request 878 (`evidence/flips_pr878.md`) | 9 of 20 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips |
| three faster programs (`evidence/flips_paces.md`) | 0 of 30 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 60: does not flip |
| press control near 6 N (`evidence/push_force6.md`) | 0 of 10 change |

The effect is smaller than with the demo's 0.95, and only the slow program loses runs. The faster ones still succeed but take longer (median 8.75 s to 10.7 s).

**Sensitivity to the value** (the case's seeds, `evidence/push_value.md`): success to failure 8, 8, 9 and 12 of 20 at 0.20, 0.22, 0.30 and 0.39; no failure to success. Within 0.2 to 0.3 the choice hardly matters.

**Side effects** (`scripts/side_effects.py`, `evidence/side_effects.md`; median, as is to fixed): on the case's seeds the median press stays at 10.5 to 10.6 N, the highest press rises from 25.2 to 31.0 N, pad tilt is 0.51 to 0.47 degrees. With the faster programs the highest force of any run rises from 46.5 to 79.9 N, and the most control steps above the environment's 60 N limit in one run from 1 to 3 (median 0 on both sides). That is expected: the environment compares the size of the whole force with the limit, and the force now includes real drag. No new way of ending appears: every run ends wiped or timed out.

## interactions
No fix is approved yet (`pjl/history.md (not included)` has no entry). `current.diff` equals `fix.diff`; seed 2 run with `--base current.diff` gives the same state hash (226cf5b9bc912312...) as with `--diff fix.diff`.

## video
`evidence/key.mp4`: as is (left), with this fix (right); seed 2, camera and time window of the case. Frames were looked at: the fixed pad lags and leaves more of the line.
`sim/tools/video.py pjl/cases/table_wipe-R01/runs/as_is pjl/fixes/table_wipe-F01/runs/fixed --out pjl/fixes/table_wipe-F01/evidence/key.mp4 --cam top --t0 1.5 --t1 11.5 --labels "as is" "fixed"`

## balance
Two numbers change; no knob, flag, gate or code path is added. The second number (`WipeArena`'s class default) has no effect on `Wipe`; it is changed so that the same whiteboard does not keep a second, lower value. One fixed value is used rather than a random range: a range would change the benchmark's design, and users can already set `table_friction`.

## pr_text
Use a realistic whiteboard friction in Wipe

**What this changes**
- `wipe.py`: the default sliding friction of the table goes from 0.03 to 0.22.
- `wipe_arena.py`: the class default goes from 0.01 to 0.22, so both describe the same surface. `Wipe` always passes its own value.

Torsional and rolling friction are unchanged, and a `table_friction` set through `task_config` works as before.

**Why**

The docs describe a whiteboard and a whiteboard eraser. A sliding friction of 0.03 is the tabulated value of ice on steel ([Engineering ToolBox](https://www.engineeringtoolbox.com/friction-coefficients-d_778.html)). MuJoCo uses the larger friction of the two geoms, and the pad has 0.001, so the table's value is the one that acts.

I found no reliable measurement of an eraser on a whiteboard. 0.22 is the tabulated value of dry felt on steel or cast iron ([RoyMech](https://www.roymech.co.uk/Useful_Tables/Drive/Brake_Clutch_mat.html)). Other values I found range from 0.06 (assumed in a design paper) to about 0.95 (estimated from a robot's joint torques). If you have a better number, I am happy to use it.

**Effect**

I used a scripted controller (Panda, `OSC_POSE`, 500 steps) that presses the pad on the table and follows the line. A run succeeds when all marks are wiped. "Control" changes 0.03 by 5 % up and down.

| friction 0.03 to 0.22 | success to failure | failure to success | control |
|---|---|---|---|
| slow program, first set of 20 runs | 8 of 20 | 0 | 1 of 40 |
| slow program, second set of 20 runs | 8 of 20 | 0 | 0 of 40 |
| slow program, on top of #878 | 9 of 20 | 0 | 0 of 40 |
| three faster programs | 0 of 30 | 0 | 0 of 60 |

So the change matters for slow wiping. The faster programs still succeed, but their median time goes from 8.75 s to 10.7 s.

Before choosing 0.22 I tested 0.95, which I do not propose because it rests on one estimate. These tests show how the effect grows with friction:

| friction 0.03 to 0.95 | success to failure | failure to success | control |
|---|---|---|---|
| slow program, first set | 20 of 20 | 0 | 1 of 40 |
| slow program, first set and 20 more runs, pooled | 40 of 40 | 0 | 1 of 80 |
| slow program, independent repeat on other seeds | 19 of 20 | 0 | 0 of 40 |
| slow program, on top of #878 | 15 of 20 | 0 | 0 of 40 |
| slow program, on top of #878, independent repeat on other seeds | 15 of 20 | 0 | 0 of 40 |
| three faster programs | 26 of 30 | 0 | 0 of 60 |
| three faster programs, independent repeat on other seeds | 28 of 30 | 0 | not run |
| one faster program, on top of #878 | 10 of 10 | 0 | 0 of 20 |

At values between, the slow program loses 9 of 20 at 0.21 (independent repeat, other seeds; control 0 of 40) and 12 of 20 at 0.39 (first set; control 1 of 40), with no failure to success.

- In 17 other environments, each with Panda and Sawyer, trajectories under seeded random actions are bit-identical.
- The outcome of `python -m pytest` is the same with and without the change. In my setup 1 test fails and 2 files do not import either way, because the `mink` controller and the `h5py` package are missing.

**Please note**
- `Wipe` results will differ from earlier versions, and policies trained with 0.03 may need retraining.
- To get the old behaviour, pass a `task_config` with `table_friction` set to `[0.03, 0.005, 0.0001]`.

To check the value:
```python
import robosuite as suite

env = suite.make("Wipe", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
print(env.sim.model.geom_friction[env.sim.model.geom_name2id("table_collision")])
```

