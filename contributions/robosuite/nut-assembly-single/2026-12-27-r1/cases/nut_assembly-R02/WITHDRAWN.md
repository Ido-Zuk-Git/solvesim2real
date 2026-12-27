an artifact of this scene's controller rather than a demonstrated simulator bug: the scripted lowering is marginal (nuts ride the peg rim even in as-is runs), the flips depend on the controller's fixed target offset and lowering speed, and the Menagerie finger values belong to a different actuator model (kp=100 tendon servo with velocity damping) than robosuite's kp=1000 position servo, where they make the fingers oscillate.

## What is real and what is not

The Panda gripper finger slide joints in `robosuite/models/assets/grippers/panda_gripper.xml:30,40`
have `damping="100" armature="1.0" frictionloss="1.0"`, while MuJoCo Menagerie's Panda model has
damping 1, armature 0.1 and no frictionloss on the same joints [S1]. The difference is real, and
using Menagerie's values flips 5 of 20 middle-third seeds from success to failure (harmless ±5 %
of the original parameters flips 0 of 40), with the failed seeds ending tilted on the peg rim.
But the correction is not established as a simulator bug that matters:

1. **The flip is an artifact of this scene's controller.** The scripted controller lowers the nut
   toward `peg + XY_OFFSET`, with a fixed `XY_OFFSET = (-0.004, 0)` in `cases/nut_assembly/run.py`
   (scene code, not simulator). That uses 4 mm of the hole clearance (6.75 mm per side for the
   square nut, 11.2 mm radial for the round nut; SCENE.md (not included) geometry), leaving 2.75 mm / 7.2 mm for
   tracking error. Logged state shows the nut catches the peg rim during lowering in the as-is
   runs too: seed 27 as-is sits at z = 0.924-0.931 m from t=7.5 to 10.0 s and only drops through
   the hole when the gripper releases (final z 0.8300 m); corrected stays on the rim and is pushed
   up to z = 0.951 m, tilt 20.8 deg, xy error 0.0295 m. Seed 36 as-is is likewise stuck at
   z = 0.924 m from t=7.5 to 9.0 s before release frees it; corrected ends at z = 0.9495 m, tilt
   22.9 deg (`runs/analysis/measure.py`, `evidence/measurements.json`).
2. **Small scene-only controller changes move or remove the flips** (`evidence/controller_variants.md`,
   all run outputs `runs/variants/`):
   - `XY_OFFSET` -0.004 -> -0.002 (only target offset changed): the 5 flipped middle-third seeds
     27,29,32,33,36 change from 0/5 to 4/5 corrected success (only 36 fails), while as-is stays
     5/5 success. On first-third flipped seeds 1,2,3,4,6 the same offset gives 2/5 corrected
     success, so the outcome is a sensitive function of the scripted target, not an intrinsic
     simulator failure.
   - Slower lowering (only `_lower`: `z_desc` step 0.008 -> 0.004 m/step, `max_lin` 0.015 -> 0.008):
     on middle-third seeds 20-39, as-is 20/20 succeed and corrected 18/20 succeed; all five flipped
     seeds 27,29,32,33,36 are rescued, while two other seeds (35,39) now fail. The outcome under
     corrected physics is being decided by the controller's insertion margin/speed.
   - Seed 36 corrected fails at `XY_OFFSET` -0.001, -0.0025, -0.003 and -0.002 but succeeds under
     slow lowering with either -0.004 or -0.002 offset.
3. **The proposed correction mixes two gripper models and creates an unphysical oscillation.**
   Menagerie's finger joints are driven by one tendon actuator with position gain 100 and velocity
   feedback damping 10, and an equality constraint between the fingers [S1]; robosuite drives two
   independent position actuators with kp=1000 and no velocity feedback
   (`panda_gripper.xml:10-11`). With robosuite's servo, the Menagerie joint values give an isolated
   damping ratio zeta = 1/(2 sqrt(1000*(0.11+0.1))) = 0.035 (as-is damping 100, armature 1.0:
   zeta = 1.50). Logged finger qpos during carry (t=4.0-6.5 s) oscillates with 10.39 mm range
   (seed 27) and 15.01 mm (seed 36) corrected, versus 0.12 mm and 0.20 mm as-is
   (`evidence/measurements.json`). The flips are therefore not controller-independent; they come
   from this mixing plus the scripted rim collision.
4. **The original block is deliberate robosuite tuning, not a stale mistake.** Commit 348ecffe
   "tune panda and rethink grippers" [S2] set kp=1000 and added armature=1.0/frictionloss=1.0 to
   the same joints (the identical block in rethink_gripper.xml); no upstream issue reports these
   values [S3]; upstream robosuite treats gripper joint damping/frictionloss as task/controller
   tuning (PR 864 lowered new SO-101 gripper values because the scripted pick failed with servo
   values [S4]). Menagerie's numbers are themselves a model choice for a different actuator, not
   measured hardware properties, so "the real system would do the same" is not established.

## What was tested (commands, evidence files, sources)

- Settled `demo.diff` (= Menagerie finger values: damping 1, armature 0.1, frictionloss 0) on
  first-third seeds 0-4:
  `python3 pjl/flip.py --out pjl/cases/nut_assembly-R02/runs/settle_first_third --seeds 0-4 --base pjl/cases/nut_assembly-R02/base.diff --push finger_dyn_menagerie=pjl/scout/runs/r02/pushes/finger_dyn_menagerie.diff --push finger_damping_1=pjl/scout/runs/r02/pushes/finger_damping_1.diff --push pad_solref_default=pjl/scout/runs/r02/pushes/pad_solref_default.diff`
  -> `finger_dyn_menagerie` 4/5 success->failure, `finger_damping_1` 4/5, `pad_solref_default`
  1/5 (`runs/settle_first_third/pushes.md`). `demo.diff` regenerated from `runs/sim` against
  `pjl-base`.
- Middle-third flip test:
  `python3 pjl/flip.py --out pjl/cases/nut_assembly-R02/runs/flips --base pjl/cases/nut_assembly-R02/base.diff --fix pjl/cases/nut_assembly-R02/demo.diff --harmless pjl/scout/runs/r02/pushes/finger_dyn_harmless_up.diff --harmless pjl/scout/runs/r02/pushes/finger_dyn_harmless_down.diff --seeds 20-39`
  -> `5 of 20 results change (5 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips`
  (`evidence/flips.md`); flipped seeds 27,29,32,33,36.
- Logged as-is and corrected seed 27 (`runs/as_is/`, `runs/corrected/`), and seed 36
  (`runs/s36_as_is/`, `runs/s36_corrected/`): metrics above; extraction script
  `runs/analysis/measure.py` -> `evidence/measurements.json`.
- Controller variants (only copies of `cases/nut_assembly/run.py` changed; simulator and demo
  unchanged): `runs/variants/{xy_m002,xy_m001,xy_m0025,xy_m003,xy_zero,xy_m008,slow_xy_m004,slow_xy_m002}/`,
  summary and commands in `evidence/controller_variants.md`.
- Sources (saved notes `evidence/sources.md`):
  - S1 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/panda.xml (copy `pjl/scout/runs/r02/sources/menagerie_panda.xml`) | line 9 joint default armature 0.1, damping 1; lines 11-13 finger class; lines 252-277 tendon `split` actuator8 gainprm 0.015686 biasprm `0 -100 -10`, forcerange ±100, joint equality constraint | Menagerie values are paired with a tendon position/velocity servo (kp 100, damping 10), not robosuite's two independent kp=1000 position servos.
  - S2 | https://api.github.com/repos/ARISE-Initiative/robosuite/commits/348ecffec20f35e768eb150204dbd7641d498231 (and local `git -C sim/robosuite show 348ecffe`) | commit "tune panda and rethink grippers" changes kp 1000000 -> 1000 and adds armature=1.0, frictionloss=1.0 to finger_joint1/2 of panda_gripper.xml and the same block to rethink_gripper.xml | deliberate tuning block.
  - S3 | https://api.github.com/search/issues?q=repo:ARISE-Initiative/robosuite+%22finger_joint%22 and searches for finger/gripper damping (read 2026-12-26) | no issue or PR reporting these Panda finger joint values; PR 878 leaves them unchanged | no upstream bug report.
  - S4 | https://api.github.com/repos/ARISE-Initiative/robosuite/pulls/864 (body read 2026-12-26) | SO-101 gripper PR: with hardware-derived damping/frictionloss servo values the scripted pick succeeded 23/30 instead of 30/30, so values were lowered to 0.1/0.01 for robosuite's controllers | robosuite convention: gripper joint damping/frictionloss are controller/task tuning.

## Which explanation holds

The alternative "an artifact of this scene's controller rather than the simulator" is not refuted:
the removal/seating of the nut depends on the fixed 4 mm insertion offset and lowering speed of
the scene controller, and the same scripted lowering already catches the rim in as-is runs. In
addition, the Menagerie joint values are tied to a different actuator model and make robosuite's
servo oscillate by ~10-15 mm during carry, so the demo correction is not a clean reality-matched
fix and "intended/documented tuning" and "real system would do the same" are not refuted either.
Withdrawn instead of a case.
