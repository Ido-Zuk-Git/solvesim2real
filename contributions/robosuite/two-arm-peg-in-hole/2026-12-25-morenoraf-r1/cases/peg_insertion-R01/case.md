# peg_insertion-R01

## id
peg_insertion-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, mujoco 3.9.0

## scene
peg_insertion (TwoArmPegInHole, two Franka Panda): one arm presses a round peg on a plate held by the other arm and slides it into a square hole

## kind
wrong parameter

## claim
The peg sticks to the plate beside the hole because the simulator gives two wooden-looking parts a friction of 1.0, about twice that of real dry wood; with wood's friction it slides into the hole.

## bug_location
robosuite/models/objects/primitive/cylinder.py:36; robosuite/models/assets/objects/plate-with-hole.xml:9

## bug
The peg's class hard-codes sliding friction 1 and the plate's four boxes set none (MuJoCo's default 1), so the pair gets max(1, 1) = 1 although both parts are modelled as wood (0.25 to 0.5).

## parts
none

## demo_correction
Sets the sliding friction to 0.5 on both parts: CylinderObject's default (robosuite/models/objects/primitive/cylinder.py:36) and the plate's four boxes (robosuite/models/assets/objects/plate-with-hole.xml:9-12).
Only the bug: torsional and rolling friction, contact softness, mass and geometry keep their values; both parts must change because MuJoCo takes the larger value.
Only a demo: it changes the default of every cylinder; a real fix has to settle where the value belongs (this task, the class, or the shared default) and which value.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 3, camera close, 2.8 to 4.6 s, 4x slower: as is the tip stops at the rim (s = 47 mm at 3.6 s, then creeps to 42.8 mm by 15 s); corrected it drops in at 3.50 s
- contact.csv | measurement | both | Q1,Q2,Q3 | as is after 10 s: median tangential/normal force 0.779, minimum 0.730, s = 43.55 mm at 10 s and 42.78 mm at the end; corrected: depth 80.06 mm; also as-is seeds 0, 5, 6, 7, 8 (0.63 to 0.93)
- series_as_is.csv | log | as-is | Q1 | distance to the hole centre, depth, normal and tangential force every 20 ms
- series_corrected.csv | log | corrected | Q2 | the same for the corrected run
- contact.py | code | none | Q1 | computes contact.csv and the series from the state logs
- tilt_test.csv | measurement | both | Q3,Q5,Q7 | no robot: peg on tilted plate stays up to 44 deg as is (slides at 46), corrected stays at 26 and slides at 27
- tilt_test.py | code | none | Q7 | the tilt test
- flips.md | measurement | both | Q8 | friction 0.5: 16 of 20 results change, controls 3 of 40
- flips_mu062.md | measurement | both | Q7,Q8 | friction 0.62 (oak along the grain): 16 of 20, controls 3 of 40
- flips_mu070.md | measurement | both | Q7,Q8 | friction 0.70 (timber at 18 % moisture): 16 of 20, controls 3 of 40
- arm_model.md | measurement | both | Q7 | with a more realistic Panda arm 2 of 10 succeed; with the friction correction added 10 of 10
- arm_model.py | code | none | Q7 | makes arm_model.md

## why_problem
Simulated: the stuck contact carries friction 24.67 N at 33.49 N normal force (seed 3, t = 10.0 s), ratio 0.737 (contact.csv, columns force_10s_plate_axes_N and ratio_10s; 0.783 measured on the peg's leaning end face).
Expected for wood: at most 0.5 x 33.49 = 16.7 N [S2]; even 0.70 (moist timber [S3]) gives 23.4 N. The tip could not rest there.

## why_reality
Clean dry wood on wood: static 0.25 to 0.5; oak on oak along the grain 0.62 static, 0.48 kinetic [S2]; textbook 0.5 static, 0.3 kinetic [S1].
Timber on timber at 18 % moisture: 0.70 static, 0.48 kinetic [S3].

## sources
- S1 | https://openstax.org/books/college-physics-2e/pages/5-1-friction | OpenStax College Physics 2e, section 5.1: eq. 5.1 (static friction at most coefficient times normal force) and Table 5.1 (wood on wood 0.5 static, 0.3 kinetic) | 0.5; 0.3
- S2 | https://www.engineeringtoolbox.com/friction-coefficients-d_778.html | Engineering ToolBox, table of friction coefficients: clean wood on clean wood 0.25 - 0.5; oak on oak parallel grain 0.62 static, 0.48 sliding; aluminum on aluminum 1.05 - 1.35 static | 0.25 to 0.5; 0.62; 0.48; 1.05 to 1.35
- S3 | https://mdpi.com/2071-1050/16/10/3886 | Sustainability 16 (2024) 3886, abstract: timber-to-timber at 18 % moisture, static 0.70 and kinetic 0.48 | 0.70; 0.48
- S4 | https://mujoco.readthedocs.io/en/stable/XMLreference.html | MuJoCo XML reference, geom attribute friction, default "1 0.005 0.0001"; the rule that equal-priority geoms take the element-wise maximum by default is in the Modeling chapter, Contact parameters (https://mujoco.readthedocs.io/en/stable/modeling.html) | default 1; maximum rule
- S5 | https://robosuite.ai/docs/modules/environments.html | robosuite documentation, Two Arm Peg-In-Hole: "a board with a square hole in the center", "a long peg"; no material or friction stated | none
- S6 | https://github.com/ARISE-Initiative/robosuite/issues | GitHub issue and pull request search for "friction" (27 results), "peg" (13) and "CylinderObject" (2) on 2026-12-25: titles read, and the text of 73, 90, 151, 351 and 463; none about this value | none
- S7 | https://raw.githubusercontent.com/frankarobotics/franka_description/main/robots/fer/joint_limits.yaml | Franka's own description file, joint5: effort 12.0 (N m) | 12

## strongest_objection
robosuite names no material: wood is only implied by the textures (red-wood.png, WoodGreen), and bare aluminium on itself reaches 1.05 to 1.35 [S2].
Answer: the textures are the model's only statement of material, both say wood, and no wood value found reaches the 0.737 needed at 10 s (minimum over the stick 0.68 at 5.7 s, above every dry value; with 0.70 the results still flip); the value 1 is MuJoCo's default, not a choice for a material.
Also: robosuite's own success check already passes with the tip beside the hole (as is 15 of 20 runs, corrected 20 of 20: benchmark_success in runs/flips), so by that check 5 results change, not 16; the scene's test also requires the tip through the plate.

## flips
16 of 20 results change (0 success to failure, 16 failure to success); a harmless change flips 3 of 40: flips

## alternatives
- intended or documented behavior | a stated reason for 1 or a stated material that has it | plate-with-hole.xml:9-12 sets no friction; the comment at cylinder.py:34 names solref, solimp and joint defaults, not friction; docs name no material [S5]; no issue found [S6] | refuted
- an artifact of this scene/controller/recording rather than the simulator | no error without the controller or with another robot | tilt_test.csv (no robot): stays at 44 deg, slides at 46; flips.md: 9 of 10 sawyer and 7 of 10 panda results change | refuted
- the real system would do the same | wood coefficients of at least 0.737 | highest found 0.62 dry [S2], 0.70 at 18 % moisture [S3]; with both values 16 of 20 results still change (flips_mu062.md, flips_mu070.md) | refuted
- the parts are meant to be another material | no material cue, or a metal or rubber cue | both textures are wood (plate-with-hole.xml:3, two_arm_peg_in_hole.py:342); nothing in the model points to metal | refuted
- any small change flips this scene | as many flips from a 5 % change of the same values | 3 of 40 against 16 of 20 (flips.md) | refuted
- the arm model is wrong, not the friction (candidates C02, C03) | success once the arm is realistic | arm_model.md, with joint 5 limited to 12 Nm [S7] and lower inertias: arm changes only 2 of 10, arm and friction 10 of 10 | refuted
- a contact-detection artifact of the engine | sticking only where contact normals are misreported | 503 of 5950 slide steps have one reversed normal (2 % of the normal force), left out of the ratios; with them the median after 10 s is the same, 0.779; seed 0 has none and sticks at ratio 0.68 (contact.csv) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/peg_insertion-R01
D=$CASE/evidence/diffs
$RUN --seed 3 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 3 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 2 --t1 6 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam close --t0 2.8 --t1 4.6 --slow 4 --labels "as is" "corrected"
for s in 0 5 6 7 8; do $RUN --seed $s --out $CASE/runs/log/a$s --base $CASE/base.diff; done
$PY $CASE/evidence/contact.py $CASE/evidence $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/log/a0 $CASE/runs/log/a5 $CASE/runs/log/a6 $CASE/runs/log/a7 $CASE/runs/log/a8
MUJOCO_GL=disabled CAP=4G pjl/capped.sh $PY $CASE/evidence/tilt_test.py $CASE/evidence/tilt_test.csv $CASE/runs/as_is/run.json "as is" $CASE/runs/corrected/run.json corrected
S='--harmless '$D/up.diff' --harmless '$D/down.diff' --seeds 0-9 --base '$CASE/base.diff
python3 pjl/flip.py --out $CASE/runs/flips --fix $CASE/demo.diff $S --scene "panda=$RUN" --scene "sawyer=$RUN --variant sawyer"
python3 pjl/flip.py --out $CASE/runs/flips062 --fix $D/mu062.diff $S --scene "panda=$RUN" --scene "sawyer=$RUN --variant sawyer"
python3 pjl/flip.py --out $CASE/runs/flips070 --fix $D/mu070.diff $S --scene "panda=$RUN" --scene "sawyer=$RUN --variant sawyer"
# flips.md, flips_mu062.md, flips_mu070.md in evidence/ are copies of the three flips.md
for s in 0 1 2 3 4 5 6 7 8 9; do $RUN --seed $s --out $CASE/runs/armfix/fix$s --base $CASE/base.diff --diff $D/arm_plus_demo.diff --no-log; done
python3 $CASE/evidence/arm_model.py $CASE/evidence/arm_model.md $CASE/runs/armfix pjl/scout/runs/r01/flip_panda/flips.json
```
