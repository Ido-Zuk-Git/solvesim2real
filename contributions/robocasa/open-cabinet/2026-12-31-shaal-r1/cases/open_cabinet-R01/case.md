# open_cabinet-R01

## id
open_cabinet-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with robocasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes none, MuJoCo 3.3.1

## scene
RoboCasa OpenCabinet: a Franka Panda on a mobile base opens the one or two doors of a kitchen cabinet along a published human demonstration; key run variant pretrain, seed 3

## kind
absent physics + wrong modeling + wrong parameter

## claim
A simulated kitchen cabinet door stays wherever the robot leaves it, scrapes on its own cabinet and weighs 0.2 kg; a real one swings free, weighs about 6 kg and pulls itself shut when left less than about 23 degrees open.

## title
Kitchen cabinet doors have the wrong hinge: no self-closing spring, the panel scrapes its own frame, and it weighs 0.2 kg

## bug_location
robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml:23; robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml:31; robocasa/models/assets/fixtures/cabinets/cabinet_single.xml:24; robocasa/models/fixtures/cabinets.py:435; robocasa/models/fixtures/cabinets.py:438; robocasa/models/fixtures/cabinets.py:558; robocasa/models/fixtures/cabinets.py:559; robocasa/models/fixtures/cabinet_panels.py:670

## bug
The door joints of robocasa's cabinets have damping only (no spring, no dry friction), a pivot that swings the door's back edge into the carcass without excluding that contact, and panels of density 10 kg/m^3.

## parts
- P1 | the hinge has no closing torque and no dry friction, only damping 2 N m s/rad | robocasa/models/assets/fixtures/cabinets/cabinet_hinge.xml:31 | kept
- P2 | the door collides with the carcass it hangs on: the back edge is up to 1.89 mm inside it between 5 and 45 degrees | robocasa/models/fixtures/cabinets.py:559 | kept
- P3 | panel density 10 kg/m^3: a 0.547 x 0.917 m door weighs 0.217 kg instead of about 6.3 kg | robocasa/models/fixtures/cabinet_panels.py:670 | kept

## demo_correction
Stand-in in robosuite/utils/binding_utils.py (MjSim: constructor, from_xml_string, step2), only for joints named "...doorhinge": closing torque from a measured curve (peak 3.66 N m, 0 at 30 degrees), friction 0.56 N m, damping 0.3 N m s/rad, 12.6 kg/m^2, no contact between a door and its own carcass.
Only the bug: every other body, joint and contact is unchanged. The three parts are one hinge and one panel; the weight cannot be corrected without P2, because the scraping force grows with the door's inertia.
Only a demo: it patches the compiled model from robosuite. A real fix belongs in robocasa and must settle the spring's form, other cabinet kinds, and doors that overlap neighbouring fixtures (pretrain seed 16).

## evidence
- key.mp4 | video | both | Q1,Q2,Q8 | pretrain seed 3, top camera, 9.6-18.4 s, real time: released at 10.6 s, the door coasts to 8.7 and is at 8.0 degrees at 14.4 s as is; corrected it reaches 4.8 degrees, is shut at 10.8 s and the task fails
- run_door.json | measurement | both | Q1,Q2,Q3 | the two key runs every 0.05 s: untouched 10.60-14.40 s as is; largest angle of that door 4.8 degrees corrected; frame torque 11.8 N m mean at 17-29 degrees as is, 0 corrected
- door_alone.json | measurement | both | Q1,Q3,Q4,Q7 | no robot: released at 5-22 degrees the door stays as is and shuts in 0.16-1.0 s corrected; opening torque 0.35 N m at 4 and 9.22 N m at 20 degrees as is, 4.17 and 1.59 corrected
- geometry.json | measurement | as-is | Q3,Q4 | door dimensions and overlap with the carcass, at most 1.89 mm at 25 degrees
- jain_cabinet.csv | measurement | none | Q1,Q2 | the measured opening force of a real cabinet door [S1], read off the published figure
- fixture_joints.md | code | none | Q6 | robocasa's ovens, fridges, dishwashers, microwaves: spring and friction in all 150 files; cabinets: in none
- flips.md | measurement | both | Q8 | the flip test on unused seeds
- flips_pooled.md | measurement | both | Q8 | the same pooled with the Scout's third
- flips_invalid_control.md | measurement | both | Q8 | a first run of the same test whose control was wrong (see flips); it also shows that the correction moved by 5 % flips the same 5 seeds
- variants.md | measurement | both | Q3,Q7 | seven other corrections on the same 26 pairs: 3 to 6 change
- clear_neighbours.md | measurement | both | Q7 | the correction plus clearance to neighbouring fixtures: the same 5 pairs change
- run_door_p16.json | measurement | both | Q1,Q7 | pretrain seed 16 with that clearance: left at 14.6 degrees for 3.15 s as is; corrected it swings to 16.6 degrees and is shut by itself 0.6 s after the release
- grip30.md | measurement | both | Q5,Q7,Q8 | the flip test with the real hand's lowest grip, 30 N, and finger friction 0.85 (pad) and 0.4: 5 of 26, control 1 of 52
- grip70.md | measurement | both | Q5,Q7 | the same with 70 N: 3 of 26, control 1 of 52, unclear
- grip70_pooled.md | measurement | both | Q5,Q7 | 70 N, pooled with target 0-15, pretrain 0-9: 6 of 52, control 1 of 104
- first_third.md | measurement | both | Q3 | on the Scout's 26 pairs nothing changes without the spring; 3 change with the hinge alone

## why_problem
Pretrain seed 3, as is: the hand leaves the right door at 10.6 s; the untouched door is at 8.0 degrees at 14.4 s (evidence/run_door.json). Expected: shut, because a real hinge closes a resting door below about 23 degrees [S1].
Door alone, no robot: left at 5, 15, 22 degrees it is at 5.0, 13.8, 21.5 degrees 4 s later (evidence/door_alone.json); expected 0.
Opening torque at 4 and 20 degrees: 0.35 and 9.22 N m; expected 4.1 and 1.5 N m, from [S1] with a lever arm of estimate: 0.4 m, cabinet radii in Figure 5 of [S1].

## why_reality
"Most cabinets have a spring-like mechanism in their hinge" [S1]; the measured door needs 9-11 N near shut and 1.4 N wide open, so its spring beats its friction below 23 degrees [S1]; makers give 35 degrees [S2] and about 20 degrees [S3].
Fibreboard weighs 11.6 kg/m^2 (16 mm) to 13.1 kg/m^2 (18 mm) [S4], so this 0.502 m^2 door weighs about 6.3 kg.
Doors are mounted with a minimum reveal "to keep the door from binding" [S5]. Hinge damping: estimate: 0.3 N m s/rad, small enough that the measured force shows no clear speed effect.

## sources
- S1 | https://sites.gatech.edu/hrl/wp-content/uploads/sites/231/2016/05/biorob10_everyday_mechanics.pdf | A. Jain, H. Nguyen, M. Rath, J. Okerman, C. C. Kemp, “The Complex Structure of Simple Devices”, BioRob 2010: Figure 1 (lower middle) and its caption, Figure 3, Figure 5 (radii of cabinets), Section IV-D | force curve 9-11 N near shut, 1.4 N wide open; spring in most cabinets
- S2 | https://www.hettich.com/cs-cz/hettich-sensys-grounding-page-for-the-product | Hettich, Sensys hinge, product page: “large self-closing angle of 35°”; version without automatic closing “For handle-less applications” | 35 degrees; spring-free version for handle-less doors
- S3 | https://patents.google.com/patent/US20220195776A1/en | US patent application 2022/0195776 A1, furniture hinge: “dead point condition … at an opening angle of about 20°” | about 20 degrees
- S4 | https://cdn.shopify.com/s/files/1/0578/1861/1764/files/Trade-Essentials-MDF-Raw-Brochure.pdf | Trade Essentials, MDF brochure, table “General Board Weight”: 16 mm 11.6 kg/m², 18 mm 13.1 kg/m² | 12.6 kg/m^2, between 16 and 18 mm
- S5 | https://static.richelieu.com/documents/docsPr/19/3L/61/01/80/193L610180/1069056.pdf | Blum hinge sheet (Richelieu 1069056), “Minimum reveal”: “A minimum reveal per door is required to keep the door from binding” | a gap is required
- S6 | https://mujoco.readthedocs.io/en/stable/computation/index.html | MuJoCo documentation, Computation, collision detection: bodies in contact “cannot belong to a parent and a child body, unless the parent is the world body”; welded bodies count as one | door and carcass are not exempt from contact
- S7 | https://github.com/robocasa/robocasa | RoboCasa repository, issues and pull requests found for “door” and “hinge” (12 results; titles read; none about cabinet hinges) | no report of this defect
- S8 | https://download.franka.de/documents/220010_Product%20Manual_Franka%20Hand_1.2_EN.pdf | Franka Hand product manual 1.2, technical data: “Grasping (continuous) force adjustable 30-70” N | 30-70 N

## strongest_objection
The missing spring, first in the claim, decides few unused results: all four new failures there (pretrain 16, 17, 19, target 25) also appear without it, only the new success (pretrain 18) needs it (variants.md, no_spring); on the Scout's pairs all three flips need it (first_third.md). Spring-free hinges are sold [S2].
Answer: the claim is the whole door (P1-P3), and it flips 5 of 26 against 0 of 52. The spring-free version is sold "for handle-less applications" [S2]; these doors have handles.
The replayed hand does not react to a shut door, so a flip shows that the recording no longer fits, not that a reacting robot would fail.

## flips
5 of 26 results change (4 success to failure, 1 failure to success); a harmless change flips 0 of 52: flips
Unused seeds: target 16-31, pretrain 10-19. 52 of the 104 runs were reused from the first test named below.
8 of 52 results change (7 success to failure, 1 failure to success); a harmless change flips 1 of 104: flips
The second line is pooled with target 0-15, pretrain 0-9 (the Scout's seeds; the correction was settled on six of them; the key run, pretrain 3, is one of them).
Disclosed: this is the second flip test on the unused seeds. The first, with the same demo.diff, used as its harmless change the corrected door moved by 5 % instead of the uncorrected one, and printed: "5 of 26 results change (4 success to failure, 1 failure to success); a harmless change flips 10 of 52: does not flip" (evidence/flips_invalid_control.md). Those 10 are the same 5 seeds twice: that diff contained the correction. demo.diff was not changed in between.
With the real hand's grip [S8] and finger friction as the base, unused seeds: 30 N: "5 of 26 results change (2 success to failure, 3 failure to success); a harmless change flips 1 of 52: flips"; 70 N: "3 of 26 results change (2 success to failure, 1 failure to success); a harmless change flips 1 of 52: unclear"; 70 N pooled with target 0-15, pretrain 0-9: "6 of 52 results change (3 success to failure, 3 failure to success); a harmless change flips 1 of 104: flips".

## alternatives
- intended or documented behavior | the makers would leave springs out of every door, or say so | spring and friction are in all 150 oven, fridge, dishwasher and microwave files and in none of the 3 cabinet files (fixture_joints.md); 12 issues and pull requests on doors or hinges, none on cabinet hinges [S7] | refuted
- an artifact of this scene's controller rather than the simulator | without a robot the door would close | door alone, released at nine angles from 5 to 45 degrees: never closes as is (door_alone.json) | refuted
- the real system would do the same | real hinges would have no spring | "Most cabinets have a spring-like mechanism in their hinge" [S1]; self-closing angle 35 degrees [S2] | refuted
- the flips depend on the assumed hinge strength | other plausible hinges would flip nothing | lever arm 0.3 and 0.5 m, half friction, closing below 20 or from 35 degrees, old weight and damping (row spring_only): 3 to 6 of 26 (variants.md) | refuted
- the flips come from an error of the correction | they would vanish without the error | in pretrain 16 the shut door overlaps a stove hood by 1 degree and the spring jams it there; with that contact removed the same 5 pairs flip and the door opens to 16.6 degrees, then shuts itself (clear_neighbours.md, run_door_p16.json) | refuted
- the simulated hand is weaker than the real one | with a real grip nothing would flip | 30 N: 5 of 26, control 1 of 52; 70 N: 3 of 26, control 1 of 52 (unclear), pooled 6 of 52, control 1 of 104 (grip30.md, grip70.md, grip70_pooled.md); range 30-70 N [S8] | refuted
- the contact with the carcass is real rubbing | real doors would scrape between 5 and 45 degrees | the overlap follows from one pivot 28.9 mm in front of the back face (geometry.json); hinges need a set gap so that doors do not bind [S5]; as is it takes 9.2 N m at 20 degrees against 1.5 N m measured [S1] | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
# the last line of the flip tables (how many runs were reused) depends on pjl/cache; everything else is the same each time
CASE=pjl/cases/open_cabinet-R01
E=$CASE/evidence
T1="target=python3 sim/tools/run.py@16-31"; T2="pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
mkdir -p $CASE/runs/sources
$RUN --seed 3 --variant pretrain --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 3 --variant pretrain --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $E/angles --t0 9.6 --t1 18.4 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $E/key.mp4 --cam top --t0 9.6 --t1 18.4 --labels "as is" "corrected"
ffmpeg -v error -y -ss 4.2 -i $E/key.mp4 -frames:v 1 $E/key_poster.png
$PY $E/run_door.py $E/run_door.json $CASE/runs/as_is $CASE/runs/corrected
$PY $E/door_alone.py $E/door_alone.json $CASE/runs/as_is $CASE/runs/corrected $CASE/demo.diff 1
$PY $E/geometry.py $E/geometry.json $CASE/runs/as_is 1
$PY $E/fixture_joints.py $E/fixture_joints.md
curl -sSL -o $CASE/runs/sources/jain.pdf https://sites.gatech.edu/hrl/wp-content/uploads/sites/231/2016/05/biorob10_everyday_mechanics.pdf
pdftoppm -r 500 -f 1 -l 1 -x 2450 -y 2150 -W 650 -H 480 -png -singlefile $CASE/runs/sources/jain.pdf $CASE/runs/sources/jain
$PY $E/digitize_jain.py $CASE/runs/sources/jain.png $E/jain_cabinet.csv
$RUN --seed 16 --variant pretrain --out $CASE/runs/p16_as_is --base $CASE/base.diff
$RUN --seed 16 --variant pretrain --out $CASE/runs/p16_clear --base $CASE/base.diff --diff $E/variants/clear_neighbours.diff
$PY $E/run_door.py $E/run_door_p16.json $CASE/runs/p16_as_is $CASE/runs/p16_clear
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $E/harmless_up5.diff --harmless $E/harmless_dn5.diff --scene "$T1" --scene "$T2" --all
cp $CASE/runs/flips/flips.md $E/flips.md
python3 pjl/flip.py --out $CASE/runs/flips_pooled --base $CASE/base.diff --fix $CASE/demo.diff --harmless $E/harmless_up5.diff --harmless $E/harmless_dn5.diff --scene "target=python3 sim/tools/run.py@0-31" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@0-19" --all
cp $CASE/runs/flips_pooled/flips.md $E/flips_pooled.md
python3 pjl/flip.py --out $CASE/runs/flips_invalid_control --base $CASE/base.diff --fix $CASE/demo.diff --harmless $E/corrected_up5.diff --harmless $E/corrected_dn5.diff --scene "$T1" --scene "$T2" --all
cp $CASE/runs/flips_invalid_control/flips.md $E/flips_invalid_control.md
python3 pjl/flip.py --out $CASE/runs/sens --base $CASE/base.diff --push r30=$E/variants/r30.diff --push r50=$E/variants/r50.diff --push shut_below_20=$E/variants/shut_below_20.diff --push hettich35=$E/variants/hettich35.diff --push half_friction=$E/variants/jain_f07.diff --push no_spring=$E/variants/jain_nospring.diff --push spring_only=$E/variants/spring_only.diff --scene "$T1" --scene "$T2"
cp $CASE/runs/sens/pushes.md $E/variants.md
python3 pjl/flip.py --out $CASE/runs/clear --base $CASE/base.diff --push clear_neighbours=$E/variants/clear_neighbours.diff --scene "$T1" --scene "$T2"
cp $CASE/runs/clear/pushes.md $E/clear_neighbours.md
for g in 30 70; do
python3 pjl/flip.py --out $CASE/runs/gripflips$g --base $E/variants/real_grip_$g.diff --fix $CASE/demo.diff --harmless $E/harmless_up5.diff --harmless $E/harmless_dn5.diff --scene "$T1" --scene "$T2" --all
cp $CASE/runs/gripflips$g/flips.md $E/grip$g.md
done
python3 pjl/flip.py --out $CASE/runs/gripflips70_pooled --base $E/variants/real_grip_70.diff --fix $CASE/demo.diff --harmless $E/harmless_up5.diff --harmless $E/harmless_dn5.diff --scene "target=python3 sim/tools/run.py@0-31" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@0-19" --all
cp $CASE/runs/gripflips70_pooled/flips.md $E/grip70_pooled.md
python3 pjl/flip.py --out $CASE/runs/first_third --base $CASE/base.diff --push no_spring=$E/variants/jain_nospring.diff --push spring_only=$E/variants/spring_only.diff --push clear_neighbours=$E/variants/clear_neighbours.diff --scene "target=python3 sim/tools/run.py@0-15" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@0-9"
cp $CASE/runs/first_third/pushes.md $E/first_third.md
$PY $E/build_figures.py $CASE $E/figures.json
$PY $E/build_page.py $CASE $E/figures.json $CASE/explanation.html
```
