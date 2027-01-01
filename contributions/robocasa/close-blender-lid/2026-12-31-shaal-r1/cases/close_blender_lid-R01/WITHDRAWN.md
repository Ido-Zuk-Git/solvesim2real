minor: 1 of 10 results change (1 success to failure, 0 failure to success); a harmless change flips 2 of 20: does not flip

# What is wrong (real, but it does not decide the result)
The Panda's fingers sink millimetres into hard plastic blender lids. 8 of the 25 lid files soften their contact (`solref="0.01 1.8" solimp="0.8 0.95 0.02"`, for example robocasa `Blender026_Lid/model.xml:14`); the other lids checked in the scene use MuJoCo's default or stiffer values.

| depth at rest, one finger on the rim of Blender026 (rim plate 1.86 mm thick) | 10 N | 25 N | 70 N |
|---|---|---|---|
| lid file as is | 1.96 mm | 3.96 mm | 6.48 mm |
| MuJoCo's default contact | 0.65 | 1.26 | 3.54 |
| `demo.diff` (solref 0.004 1, solimp 0.95 0.99 0.001) | 0.02 | 0.06 | 0.15 |
| estimate, softest listed ABS, E = 1.4 GPa [S1] | 0.0006 | 0.0016 | 0.004 |
| estimate, softest listed rubber, E = 0.01 GPa [S1] | 0.08 | 0.19 | 0.53 |

- `evidence/press.csv`, made by `evidence/press.py` (only the lid, a table and the finger mesh: no robot, no controller). The last two rows are F(1 - nu^2)/(2 E a) [S2] with a = 5 mm and nu = 0.35 / 0.5 (estimates: patch about the size of the finger's overlap with the rim). They leave out bending of the thin plate.
- So as is the lid is over 10 times softer than solid rubber at every force. A soft lid as the real material does not explain it.
- Not this controller's doing: in 12 of 12 human demonstrations of kitchen 6 the fingers go 3.5 to 9.9 mm into the lid, median 7.4 (`evidence/demos_kitchen6.csv`); 5 each in kitchens 7 and 3: 1.1-4.4 and 2.4-5.2 mm.
- Not the collision shapes: at the end of the descent of seed 0 the finger's collision hull and its drawn mesh agree within 0.2 mm at the tip, and the rim top is 10.5 mm in the drawn lid and 10.4 mm in the boxes.

# Parts
- P1 softened lids, P2 lids at default softness | kept as a minor defect; `demo.diff` corrects both.
- P3 gripper limit 20 N per finger | dropped: on the real hand the force is an argument of each grasp, without a default [S3]; 20 N is below its 70 N continuous force [S4], so it is an allowed setting, not an error.

# Flip tests
`demo.diff` was settled on seeds 0 and 19 only, and frozen before the middle third ran. The last third was not touched.

| correction | seeds | result |
|---|---|---|
| **lid contact (`demo.diff`)** | middle third (unused) | **1 of 10; harmless 2 of 20: does not flip** (`evidence/flips.md`) |
| lid contact + 70 N | middle third | 4 of 10; harmless 2 of 20: unclear (first control, contact only) |
| lid contact + 70 N | middle third | 4 of 10; harmless 3 of 20 (second control): p = 0.14 |
| lid contact + 70 N | pooled with 0,3,8,12,14,15,19,20,23,24 | 8 of 20; harmless 4 of 40: **flips** (`evidence/flips_full70.md`) |
| lid contact + 35 N | middle third | 4 of 10; harmless 3 of 20: p = 0.14 |
| lid contact + 35 N | pooled with the same | 8 of 20; harmless 4 of 40: **flips** (`evidence/flips_full35.md`) |

The one flip of `demo.diff`, seed 21, also flips with a harmless change. The second control (`all_up.diff`, `all_dn.diff`) also moves the grip force by 5 %; it was made after the first `unclear`, because the first control left out a parameter that this correction changes.

# Against this withdrawal: the pooled result says `flips`
I do not count it, for two reasons.
1. It needs P3, which is not a bug.
2. Those flips come from one threshold of this scene's controller. In 6 of the 7 success-to-failure seeds at each force the lid is Blender020 and ends 9 to 11.4 mm from its seat. In the logged one, seed 10 at 70 N, the lid catches on the jar's rim at about 3.3 degrees; the controller backs off and tries again only above 4 degrees, so it lets go of a tilted lid. As is, the lid tips past 4 degrees and the retry follows.
   - Test: the same controller with 2.5 instead of 4 degrees (`evidence/controller_backoff/`), seeds 7, 8, 10, 14, 15, 20, 21, 26: 0 success to failure, 1 failure to success at both 35 and 70 N; every Blender020 seed succeeds with the correction (`evidence/backoff_controller.md`).
   - Limits of this test: the seeds were picked because most had flipped, and 2.5 was chosen after seeing seed 10. Seed 14 (Blender010, a 0.64 g lid: C01) fails with this controller both as is and corrected, so it says nothing there.

# Other explanations tested
- The flips come from hardening the lid on the jar, not the fingers: refuted. Hardening only the fingers' contact, with 35 N, changes 6 of 8, all success to failure (`evidence/finger_contact_only.md`).
- The hand cannot grasp a hard Blender026 at all (the candidate's claim that it "would stand on it"): refuted. It stands on the rim, then closes. At 20 N seed 0 fails (friction at the rim holds the fingers back), seed 19 succeeds at the third attempt, seeds 2 and 25 at the second. At 35 and 70 N all four succeed at the first (`evidence/force_friction_matrix.txt`, `evidence/flips_runs.txt`, `evidence/flips_full*.md`).
- Friction hides the effect: open. With finger friction 0.5, seeds 0 and 19 give mixed results, and seed 19 fails with and without the hard lid at 20 N; two seeds do not decide it.
- Known or already fixed: searches of robocasa's issues and pull requests for "solref", "penetration" and "blender lid" on 2026-12-31 showed no title about it. PR 256 (CloseBlenderLid) does not touch the contact. MuJoCo's softness is intended and documented, but the numbers are the model author's choice [S5].

# For the next Scout
- Raising the grip force alone makes the softness matter: 70 N with the lids as they are fails seeds 0, 3, 14, 19 (Scout) and 2, 25 (`evidence/force70_only_middle.md`); with hard lids 0, 2, 3, 19 and 25 succeed. A fix of the hand's force should come with a fix of the lids.
- The controller's 4 degree threshold decides Blender020 seeds; any candidate that flips mainly those needs the 2.5 degree check first.

# Commands
```bash
C=pjl/cases/close_blender_lid-R01; M=2,6,7,10,18,21,25,26,27,28; F=0,3,8,12,14,15,19,20,23,24
python3 sim/tools/run.py --seed 2 --out $C/runs/as_is_2 --base $C/base.diff
CAP=3G pjl/capped.sh sim/env-5ce6643f3092/bin/python $C/evidence/press.py $C/runs/as_is_2 $C/evidence/press.csv
CAP=3G pjl/capped.sh sim/env-5ce6643f3092/bin/python $C/evidence/demos.py 6 12 $C/evidence/demos_kitchen6.csv   # also 7 5, 3 5
python3 pjl/flip.py --out $C/runs/flips --base $C/base.diff --fix $C/demo.diff --harmless $C/evidence/solref_up.diff --harmless $C/evidence/solref_dn.diff --seeds $M
python3 pjl/flip.py --out $C/runs/flips_full70 --base $C/base.diff --fix $C/evidence/full_correction_70N.diff --harmless $C/evidence/all_up.diff --harmless $C/evidence/all_dn.diff --seeds $M,$F --all   # and _35N
python3 pjl/flip.py --out $C/runs/pushG --base $C/base.diff --scene "backoff=python3 sim/tools/run.py --case-dir $C/evidence/controller_backoff" --push full35=$C/evidence/full_correction_35N.diff --push full70=$C/evidence/full_correction_70N.diff --seeds 7,8,10,14,15,20,21,26
python3 pjl/flip.py --out $C/runs/pushH --base $C/base.diff --push finger_f35=$C/evidence/finger_contact_35N.diff --seeds 7,8,10,14,15,20,21,26
```
The p values are the one-sided Fisher test of `flip.py`, applied to the middle-third rows of the tables. The other diffs were made by `runs/scripts/mk.py`.

# Sources
- S1 | https://www.engineeringtoolbox.com/young-modulus-d_417.html | table: ABS 1.4-3.1 GPa, polypropylene 1.5-2, rubber (small strain) 0.01-0.1. That lids are hard plastic: a Blendtec lid is sold as "hard plastic" (https://www.webstaurantstore.com/blendtec-wildside-40-630-62-90-oz-clear-jar-with-hard-lid/8274063062.html); soft lids are sold too, hence the rubber row.
- S2 | https://en.wikipedia.org/wiki/Contact_mechanics | section "Contact between a rigid cylinder with flat end and an elastic half-space": the case used; the force law F = 2 E* a d was not read in full there (standard result).
- S3 | https://frankarobotics.github.io/libfranka/pylibfranka/latest/api/gripper.html | `grasp(width, speed, force, ...)`: force in N, no default.
- S4 | https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf | page 1: grasping force, continuous 70 N, maximum 140 N; not said whether per finger.
- S5 | https://mujoco.readthedocs.io/en/3.3.1/modeling.html | solver parameters: depth at rest = a (1 - d) timeconst^2 dampratio^2; `solmix` weights the two sides.

Minutes spent: about 80 (budget 60).
