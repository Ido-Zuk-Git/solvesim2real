# coffee_setup_mug-R01

## id
coffee_setup_mug-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, with robocasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e), MuJoCo 3.3.1

## scene
coffee_setup_mug: a Panda hand picks a mug from the counter by its handle and puts it under the coffee machine (RoboCasa CoffeeSetupMug)

## kind
wrong parameter

## claim
The simulated coffee mug weighs 15-24 g, 11 to 18 times less than the same mug in ceramic; only this lets the simulator's weak pinch on the handle carry it.

## title
Every RoboCasa object has a density of 100 kg/m3: the ceramic mug weighs 15-24 g instead of about 180-330 g

## bug_location
robocasa/models/objects/kitchen_object_utils.py:77; robocasa/models/objects/objects.py:211; robocasa/models/objects/objects.py:372 (companion repository robocasa)

## bug
One default density, 100 kg/m3, is written onto the collision pieces of every object of every category, whatever the material. The mug's own asset file has two values: 1000 kg/m3 on the collision pieces (the generic value that robocasa's script generate_mesh_coacd.py:136 writes for any asset) and 100 on the visible shape (written by mjcf_gen_utils.py:474). Neither was chosen for a mug.
The visible shape adds no mass: robosuite counts geom group 0 only (base.xml:3), and the compiled mass 22.57 g = 225.7 cm3 x 100 kg/m3, the collision pieces alone.

## parts
none

## demo_correction
In MjSim.from_xml_string (robosuite/utils/binding_utils.py:1079) it scales the mass and inertia of the mug (body obj_main) to the volume of its visible walls x 2400 kg/m3 (176-327 g).
Only the bug: shape, contact, friction, gripper and controller stay as they are. The cause is in robocasa, which --diff cannot patch, so this is a stand-in in robosuite.
Only a demo: a real fix must set material and wall volume per object category in robocasa. The density is an estimate; the weighed mugs [S1, S2] support the result.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 21, close camera, 6.8-12.0 s at half speed: the ceramic mug swings down in the hand after lift-off, the 23 g mug stays upright
- key_poster.png | other | both | Q1 | frame of key.mp4 at 9.5 s
- measure.json | measurement | both | Q1,Q3 | seed 21: mug 0.0226 / 0.327 kg; squeeze 5.9 / 6.3 N (median); turn in the hand at release 5.4 / 73.5 deg (62 deg from 7.7 to 10.1 s); with a 30 N squeeze 6.1 deg
- measure.npz | log | both | Q1 | the time series behind measure.json
- measure_mug.py | code | none | Q1 | reads the logs
- mug_mass.json | measurement | none | Q1,Q4 | five mugs: simulated 14.8-23.6 g, ceramic 176-327 g, ratio 11.0-17.6; with the asset file's 1000 kg/m3 on the collision pieces 148-236 g
- mug_mass.py | code | none | Q1 | volumes from the meshes
- grasp.json | measurement | as-is | Q4,Q5 | pinch at 8.5 s: 5.8 N per finger, lever 59.5 mm, friction coefficient 2.0; needed friction arm 0.57 mm (23 g), 8.2 mm (327 g); the pads touch the handle 8.7-9.2 mm from the pinch point
- grasp.py | code | none | Q4 | geometry of the pinch
- static_hold.json | measurement | both | Q3,Q7 | no controller, arm frozen: at the simulator's squeeze the mug gives way between 150 and 200 g; at 30 and 70 N it holds up to 357 g
- static_hold.py | code | none | Q7 | the frozen-arm test
- source_lines.txt | code | none | Q4,Q6 | every density line in robocasa's object code, in its three asset scripts and in the five asset files (1000 on the collision pieces, 100 on the visible shape), and robosuite's inertiagrouprange line; no category sets a density
- source_lines.py | code | none | Q4 | collects those lines
- settle.md | measurement | both | Q2,Q7 | first-third seeds: 2400 kg/m3, 2000 kg/m3, 300 g and 100 g change 7, 8, 7 and 7 of 10
- flips.md | measurement | both | Q8 | flip test on unused seeds, simulator's own squeeze
- flips_grip30.md | measurement | both | Q8 | the same with a 30 N squeeze
- flips_grip70.md | measurement | both | Q8 | the same with a 70 N squeeze
- flips_pr893.md | measurement | both | Q8 | the same with open robosuite PR 893 applied
- diffs/ | code | none | Q3 | the other corrections, the 5 % mass changes, the 30 N and 70 N grips, PR 893

## why_problem
Seed 21: mug mass 0.0226 kg as compiled (measure.json); its visible walls in ceramic give 0.327 kg, 14.5 times more (mug_mass.json).
The ratio does not depend on grip, friction or controller. At 0.327 kg the same pinch needs its friction at 8.2 mm from the pinch point, of 9 mm available (0.57 mm at 23 g) (grasp.json).

## why_reality
A ceramic mug 82 mm wide, 97 mm high, 3 mm wall weighs 357 g [S1]; a stoneware mug 9 cm high is listed at 0.32 kg (package details) [S2].
estimate: 2400 kg/m3 for fired ceramic, basis: search excerpts only (porcelain 2.1-2.6 g/cm3); no density page could be opened.
The real hand squeezes with 30-70 N [S4]; the simulated one gives about 6 N on this handle (measure.json).

## sources
- S1 | https://www.brildor.com/en/sublimation-mug-coloured-inside | product table: outer diameter 8.2 cm, height 9.7 cm, thickness 0.3 cm, "Mug weight (g) 357" | 357 g
- S2 | https://www.ikea.com/lt/en/p/dinera-mug-beige-60350646 | "Weight & measurements": height 9 cm, 30 cl; "Package details": weight 0.32 kg; stoneware | 0.32 kg (package)
- S3 | https://arxiv.org/pdf/2609.37771 | section 6.2 (1): RoboCasa and LIBERO use "a density of 100 kg/m3, which may not reflect their actual materials"; Table 9: two LIBERO mugs 16.46 to 250 g, 30.91 to 300 g | 100 kg/m3; 250 g, 300 g
- S4 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | technical data: "Grasping (continuous) force adjustable [N] 30-70" | 30-70 N
- S5 | https://mujoco.readthedocs.io/en/stable/XMLreference.html | geom attribute density: default 1000, "the density of water in SI units", used only when mass is unspecified | default 1000 kg/m3
- S6 | https://robocasa.ai/docs/build/html/assets/objects.html | whole page: no statement on mass, density or weight; GitHub issue search for density, mass, weight: no issue about object mass | none

## strongest_objection
The flips at the simulator's own grip need its weak squeeze (about 6 N, a separate fault, candidate C03). A real hand at 30-70 N holds a 357 g mug in the frozen-arm test, and the ceramic mug then succeeds in 13 of 20 (30 N) and 23 of 30 (70 N) episodes.
Answer: the mass is wrong by 11-18 times at any grip. The test at 30 N gives: 6 of 20 results change (5 success to failure, 1 failure to success); a harmless change flips 0 of 40: flips. At 70 N: 10 of 30 results change (4 success to failure, 6 failure to success); a harmless change flips 4 of 60: flips.
So the false mass changes results at every grip. At 70 N, 6 of the 10 changes are failure to success (reason not studied). The case does not show that a real robot would drop the mug.

## flips
11 of 20 results change (11 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
Seeds: target 20-29 and pretrain 10-19 of the middle third (not used before); the test stopped there because the answer was clear (70 N: also target 30-39).
with a 30 N squeeze (lower end of the real hand): 6 of 20 results change (5 success to failure, 1 failure to success); a harmless change flips 0 of 40: flips
with a 70 N squeeze (upper end): 10 of 30 results change (4 success to failure, 6 failure to success); a harmless change flips 4 of 60: flips
with https://github.com/ARISE-Initiative/robosuite/pull/893 applied (it changes the gripper, not the mass): 6 of 20 results change (6 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips

## alternatives
- intended or documented behavior | the docs, code comments or an issue would give the reason for 100 kg/m3 | docs page and issue searches have no statement [S6]; no code comment gives one (source_lines.txt); an audit questions the value [S3]; the same 100 goes on every category whatever its material; real mugs weigh 320-357 g [S1; S2, package weight]. The asset files do not decide it: they carry 1000 and 100, both generic script values | refuted
- an artifact of this scene's controller rather than the simulator | with the arm frozen in the as-is grasp the ceramic mug would stay | it turns 45 deg in 1 s at 327 g, 0.8 deg at 23 g (static_hold.json) | refuted
- the real system would do the same | real mugs of this size would weigh about 20 g | 357 g [S1], 320 g [S2]; even 100 g changes 7 of 10 results (settle.md) | refuted
- the correction overstates the mass | a lower density or a flat mass would change few results | 2000 kg/m3: 8 of 10; 300 g: 7 of 10; 2400 kg/m3: 7 of 10 (settle.md) | refuted
- the scene flips at any touch | mass 5 % up or down would flip as many | 1 of 40 (flips.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/coffee_setup_mug-R01
$RUN --seed 21 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 21 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 21 --out $CASE/runs/corrected_grip30 --base $CASE/evidence/diffs/grip30.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam close --t0 6.8 --t1 12.0 --slow 2 --labels "as is" "corrected"
ffmpeg -v error -y -ss 5.4 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$PY $CASE/evidence/measure_mug.py $CASE/evidence/measure.json as_is=$CASE/runs/as_is corrected=$CASE/runs/corrected corrected_grip30=$CASE/runs/corrected_grip30
$PY $CASE/evidence/mug_mass.py $CASE/evidence/mug_mass.json
$PY $CASE/evidence/grasp.py $CASE/runs/as_is $CASE/evidence/grasp.json 8.5
$PY $CASE/evidence/static_hold.py $CASE/runs/as_is $CASE/evidence/static_hold.json 8.5
python3 $CASE/evidence/source_lines.py $CASE/evidence/source_lines.txt
python3 pjl/flip.py --out $CASE/runs/settle --seeds 0-9 --push ceramic=$CASE/demo.diff --push ceramic2000=$CASE/evidence/diffs/ceramic2000.diff --push m300g=$CASE/evidence/diffs/m300g.diff --push m100g=$CASE/evidence/diffs/m100g.diff
cp -f $CASE/runs/settle/pushes.md $CASE/evidence/settle.md
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/weight_up.diff --harmless $CASE/evidence/diffs/weight_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips/flips.md $CASE/evidence/flips.md
python3 pjl/flip.py --out $CASE/runs/flips_grip30 --base $CASE/evidence/diffs/grip30.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/weight_up.diff --harmless $CASE/evidence/diffs/weight_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_grip30/flips.md $CASE/evidence/flips_grip30.md
python3 pjl/flip.py --out $CASE/runs/flips_grip70 --base $CASE/evidence/diffs/grip70.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/weight_up.diff --harmless $CASE/evidence/diffs/weight_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_grip70/flips.md $CASE/evidence/flips_grip70.md
python3 pjl/flip.py --out $CASE/runs/flips_pr893 --base $CASE/evidence/diffs/pr893.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/weight_up.diff --harmless $CASE/evidence/diffs/weight_down.diff --scene "scene=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
cp -f $CASE/runs/flips_pr893/flips.md $CASE/evidence/flips_pr893.md
```
