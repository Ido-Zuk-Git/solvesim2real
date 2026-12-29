# open_fridge-R01

## id
open_fridge-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with RoboCasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes none, MuJoCo 3.3.1

## scene
open_fridge: RoboCasa's task OpenFridge, a PandaOmron pulls open the door of a kitchen refrigerator, following published human demonstrations

## kind
absent physics + wrong parameter

## claim
The simulated refrigerator door has no seal and is as heavy as solid blocks of water (up to 104 kg), so a 2 N pull opens it and it coasts on after release; a real door needs about 25 N and weighs about 25 kg with food, and some robot attempts that succeed here would then fail.

## bug_location
robocasa/models/fixtures/fridge.py:16; robocasa/models/assets/fixtures/fridges/Refrigerator055/model.xml:70

## bug
No code or model file holds a closed refrigerator door shut, and the doors' collision solids state no density in 49 of 50 refrigerator models (Refrigerator048 writes the same 1000), so MuJoCo fills them at 1000 kg/m3.

## parts
- P1 | no door seal: a closed door is held by 1 N m of hinge friction only (1.4 to 2.9 N at the handles) | robocasa/models/assets/fixtures/fridges/Refrigerator055/model.xml:70 | kept
- P2 | door solids at the default density of water: 10 to 104 kg for doors of about 0.7 m2 | robocasa/models/fixtures/fridge.py:16 | kept

## demo_correction
In robocasa/models/fixtures/fridge.py: each upright refrigerator or freezer door gets the density that gives 36.06 kg per m2 of face [S2] and a closing torque of 25 N x handle distance - hinge friction [S1]; robocasa/environments/kitchen/kitchen.py adds that torque to the hinge, fading linearly to 0 at 0.07 rad.
Only the bug: hinge friction and damping, geometry, robot and scene are unchanged. Only a demo: one seal strength and one full food load for all fridges, a straight-line fade, a passive actuator per door, other appliances not covered.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 2, 2.4 to 4.4 s, 2x slower, wide: as is the door swings open from 3.0 s; corrected it stays shut and the fingers slip off at 3.10 s
- coast.mp4 | video | both | Q1,Q2 | seed 0, 7.0 to 9.2 s, 2x slower, from above: after release at 7.6 s the as-is door coasts past the goal, 1.414 rad, at 8.56 s (the hand brakes it slightly at 7.94-8.19 s and pushes it into its stop only from 8.58 s); the corrected one, untouched, stops at 1.321 rad
- pull_as_is.csv | log | as-is | Q1,Q3 | seed 2: angle, speed, robot torque and pull at the handle; the door moves at 14.5 N
- pull_corrected.csv | log | corrected | Q1,Q3 | seed 2: pull peaks at 23.9 N (50 ms mean), 1.1 N below the 25 N needed (4 of the 13 appliances of [S1] need less than 23.9 N); door stays within 0.001 rad
- pull_as_is_s0.csv | log | as-is | Q1,Q3 | seed 0: hand leaves at 7.62 s, 1.08 rad, 0.41 rad/s; touches the door again at 7.94-8.19 s (-0.42 N m s, brakes), 8.58-9.02 s (+7.5 N m s, into the stop, 1.574 rad) and 9.42-9.61 s
- pull_corrected_s0.csv | log | corrected | Q1,Q3 | seed 0: same release, no contact after 7.62 s, door stops at 1.321 rad
- contacts.json | measurement | both | Q1,Q3 | from the 2 ms logs: scene B contacts and impulses; as is passes 1.414 rad at 8.56 s, 0.31 rad/s, untouched (a free door: 8.52 s). Scene A corrected: single samples to 79 N, never above 25 N for more than 8 ms
- coast.json | measurement | both | Q3,Q4 | free-door equation from the release state: predicted stop 1.3217 rad, logged 1.3213; swapping the inertias swaps the outcomes
- shelf_double.txt | calculation | as-is | Q1 | scene B door: 20 shelf blocks listed twice add 6.4 of 104.2 kg
- doors_as_is.jsonl | measurement | as-is | Q1 | compiled doors of ten seeds: 10.2 to 104.2 kg, pull to open 1.4 to 2.9 N
- doors_corrected.jsonl | measurement | corrected | Q2 | the same: 23.4 to 29.4 kg, pull to open 25.0 N
- demo_coast.txt | measurement | none | Q7 | published recordings: in the one behind seed 0 the door already coasts free from 7.50 s, 1.02 to 1.48 rad
- parts.md | measurement | both | Q3 | each part alone on the six flipping runs: seal flips 3, mass flips 5
- flips.md | measurement | both | Q8 | single door, seeds 0-33
- flips_middle_third.md | measurement | both | Q8 | the first flip test, seeds 17-33 alone: 0 of 17
- flips_french_0-19.md | measurement | both | Q8 | French doors, seeds 0-19: 3 of 20, harmless 1 of 40
- flips_both_scenes_0-19.md | measurement | both | Q8 | both scenes, seeds 0-19: 6 of 40, harmless 1 of 80
- flips_french_middle.md | measurement | both | Q8 | French doors, seeds 10-19: 2 of 10, harmless 1 of 20
- sensitivity_middle_third.md | measurement | both | Q2,Q8 | seeds 17-33: empty door 3 changes, 35 N seal 2 changes
- settle_first_third.md | measurement | both | Q2 | seeds 0-9: both parts 2, empty door 3, seal alone 2, mass alone 1
- sizes_frozen.md | other | none | Q2 | the two sizes and their sources; the file was saved at 15:10, after the settling runs, but demo.diff is byte-identical to runs/d_both25full.diff, saved at 15:02:37, before the first corrected run
- harmless_up5.diff | code | none | Q8 | the harmless change: hinge friction and door density +5 %
- harmless_down5.diff | code | none | Q8 | the same, -5 %
- seal_only.diff | code | none | Q3 | P1 alone
- mass_only.diff | code | none | Q3 | P2 alone
- empty_door.diff | code | none | Q2 | both parts, door without food (15.17 kg/m2)
- seal35.diff | code | none | Q2 | both parts, seal of 35 N
- key_poster.png | plot | both | Q1 | still of key.mp4 at 4.2 s
- coast_poster.png | plot | both | Q1 | still of coast.mp4 at 8.9 s

## why_problem
Closed door opens at 2.4 N (seed 2) and 1.6 N (seed 0), expected 25 N (doors_as_is.jsonl, doors_corrected.jsonl).
Seed 0's door weighs 104 kg, inertia 16.9 kg m2; expected 25 kg, 4.1 kg m2. Released at 1.08 rad it coasts past the goal, 1.414 rad, at 8.56 s, before the hand pushes it on (contacts.json); at the real inertia it stops at 1.32 rad (coast.json).

## why_reality
13 household refrigerators, freezers and a microwave need about 15 to 35 N at the handle to start, middle value 25 N; force nearly gone after 5 degrees [S1]. US law caps the push from inside at 66.7 N [S3].
A 1.276 x 0.695 m door weighs 13.45 kg, plus 18.53 kg of food in its maker's test, 36.06 kg/m2 [S2]; another maker allows 27 to 39 kg of load [S4].

## sources
- S1 | https://sites-gatech-edu.wpmucdn.com/231/files/2016/05/biorob10_everyday_mechanics.pdf?bid=231 | Jain et al., BioRob 2010: Fig. 7 left, "Appliances" bars (read off the plot: one each at about 15, 17.5, 20, 22.5 N, four at 25, one each at 30, 32.5, three at 35); Fig. 1 top (one refrigerator: about 41 N closed, half by 2 deg, 2 to 4 N from 5 deg; 17.8 to 26.8 deg/s); Sec. IV-D | 25 N at the handle, fading by 4 deg
- S2 | https://www.ijrte.org/wp-content/uploads/papers/v8i2/B3034078219.pdf | Kapadia et al., IJRTE 8(2) 2019 (Whirlpool of India): Sec. V.B door 1276*695*71 mm; Sec. V.F bin loads 0.95, 4.27, 7.64, 5.67 kg; Sec. VII.B "Mass of RC door = 13.45kg, Food load added in RC bins = 18.53 kg" | 36.06 kg/m2 loaded, 15.17 empty
- S3 | https://www.govinfo.gov/content/pkg/CFR-2002-title16-vol2/html/CFR-2002-title16-vol2-chapII-subchapF.htm | 16 CFR 1750.5(a)(1): not above 66.7 N (15 lb) anywhere along the latch edge of the inside | upper bound 66.7 N
- S4 | https://products.geappliances.com/appliance/gea-support-search-content?contentId=22251 | GE, door weight limits table: fresh food door 60 lb (18 cu. ft.) to 87 lb (25 cu. ft.) | 27 to 39 kg allowed load
- S5 | https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html | body/geom density: "The internal default of 1000 is the density of water in SI units." | 1000 kg/m3

## strongest_objection
The first single-door flip test (seeds 17-33) gave 0 of 17, `does not flip`; the 3 of 34 comes from adding the first third afterwards and is not a confirmation: the Scout had used seeds 0-9 to pick this candidate, and seeds 0 and 2 had been seen to flip with this same demo.diff (runs/settle). On pairs the Scout never saw, both scenes: 3 of 34 against 1 of 68 (p = 0.11).
Answer: the sizes come from sources and never changed. The independent test is the Judge's, on pairs nobody had corrected before (runs/judge/flips_pooled.json, not in the counts here): 3 of 26 against 0 of 52, `flips`, p = 0.034, the smallest count that passes.

## flips
3 of 34 results change (3 success to failure, 0 failure to success); a harmless change flips 0 of 68: flips
Order of the tests, all with the same demo.diff: seeds 17-33 "0 of 17 ... 0 of 34: does not flip"; French doors 10-19 "2 of 10 ... 1 of 20: unclear"; then the first third added to both; only the French verdict was `unclear`, the case for which investigator.md allows this, the single-door one was `does not flip`: French doors 0-19 "3 of 20 ... 1 of 40: unclear", single door 0-33 the line above. The 3 of 34 is not a confirmation: seeds 0 and 2 had been seen to flip with this same demo.diff (runs/settle) before the test.

## alternatives
- intended or documented behavior | a comment, document or issue explaining a free or heavy door | none in robocasa's fixture code or its issues (GitHub search: fridge door, gasket, door mass, density, refrigerator, frictionloss); its cabinet doors get density 10 (cabinet_panels.py:670); 49 of 50 refrigerator models state no density, Refrigerator048 writes 1000.0, the engine's own default, without a comment: it changes nothing and is still water, so no sign of a chosen mass | refuted
- an artifact of this scene's controller rather than the simulator | the published recordings hold the door to the end | in the recording behind seed 0 the door follows the free-door equation within 0.01 rad from 7.50 s, 1.02 to 1.48 rad; the run lets go at 7.6 s (demo_coast.txt) | refuted
- the real system would do the same | real doors open at 2 N or weigh 100 kg | 15 to 35 N [S1]; 13.45 kg empty, 32 kg loaded [S2] | refuted
- food in the door explains the mass | 104 kg inside a door's load limit | the correction already includes 18.53 kg of food per 0.887 m2 [S2]; allowed load 27 to 39 kg [S4] | refuted
- the scene flips at any touch | flips when friction and density move by 5 % | 0 of 68 (single door), 1 of 40 (French doors) (flips.md, flips_french_0-19.md) | refuted
- only one part matters | one part alone gives every flip | seal alone 3 of the 6, mass alone 5 of the 6 (parts.md) | refuted
- the correction itself does something unreal | energy given back, pull above the measured range | the seal is a fading spring, zero beyond 0.07 rad, never pushes open; compiled pull to open 25.0 N on ten doors (doors_corrected.jsonl) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands (run under bash, from the workspace root); logged runs need PJL_CAP_SIM=4G
CASE=pjl/cases/open_fridge-R01
$RUN --seed 2 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 2 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 0 --out $CASE/runs/as_is_s0 --base $CASE/base.diff
$RUN --seed 0 --out $CASE/runs/corrected_s0 --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam wide --t0 2.4 --t1 4.4 --slow 2 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is_s0 $CASE/runs/corrected_s0 --out $CASE/evidence/coast.mp4 --cam top --t0 7.0 --t1 9.2 --slow 2 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 2.8 --t1 4.2 --labels "as is" "corrected"
ffmpeg -y -ss 3.6 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
ffmpeg -y -ss 3.8 -i $CASE/evidence/coast.mp4 -frames:v 1 $CASE/evidence/coast_poster.png
for r in as_is corrected as_is_s0 corrected_s0; do CAP=2G pjl/capped.sh $PY $CASE/evidence/door_pull.py $CASE/evidence/pull_$r.csv $CASE/runs/$r; done
CAP=2G pjl/capped.sh $PY $CASE/evidence/contacts.py $CASE/evidence/contacts.json $CASE/runs/as_is_s0 $CASE/runs/corrected_s0 $CASE/runs/corrected
$PY $CASE/evidence/coast.py $CASE/evidence/coast.json $CASE/evidence/pull_as_is_s0.csv $CASE/evidence/pull_corrected_s0.csv 16.93 4.09 1.083
export_of() { python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['export'])" $1/run.json; }
PYTHONPATH=$(export_of $CASE/runs/as_is) MUJOCO_GL=disabled CAP=3G pjl/capped.sh $PY $CASE/evidence/check_model.py $CASE/evidence/doors_as_is.jsonl 0 1 2 3 4 5 9 10 12 15
PYTHONPATH=$(export_of $CASE/runs/corrected) MUJOCO_GL=disabled CAP=3G pjl/capped.sh $PY $CASE/evidence/check_model.py $CASE/evidence/doors_corrected.jsonl 0 1 2 3 4 5 9 10 12 15
$PY $CASE/evidence/demo_coast.py $CASE/evidence/demo_coast.txt $CASE/evidence/doors_as_is.jsonl
H="--harmless $CASE/evidence/harmless_up5.diff --harmless $CASE/evidence/harmless_down5.diff"; F="french=python3 sim/tools/run.py --variant french"
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 17-33
python3 pjl/flip.py --out $CASE/runs/flips_french --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 10-19 --all --scene "$F"
python3 pjl/flip.py --out $CASE/runs/flips_pool --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 0-19 --all --scene "scene=python3 sim/tools/run.py" --scene "$F"
python3 pjl/flip.py --out $CASE/runs/flips_fr20 --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 0-19 --all --scene "$F"
python3 pjl/flip.py --out $CASE/runs/flips_single --base $CASE/base.diff --fix $CASE/demo.diff $H --seeds 0-33 --all
python3 pjl/flip.py --out $CASE/runs/settle --base $CASE/base.diff --seeds 0-9 --push both25full=$CASE/demo.diff --push both25empty=$CASE/evidence/empty_door.diff --push seal25=$CASE/evidence/seal_only.diff --push massfull=$CASE/evidence/mass_only.diff
python3 pjl/flip.py --out $CASE/runs/sens --base $CASE/base.diff --seeds 17-33 --push empty=$CASE/evidence/empty_door.diff --push seal35=$CASE/evidence/seal35.diff
python3 pjl/flip.py --out $CASE/runs/parts_s --base $CASE/base.diff --seeds 13 --push seal=$CASE/evidence/seal_only.diff --push mass=$CASE/evidence/mass_only.diff
python3 pjl/flip.py --out $CASE/runs/parts_f --base $CASE/base.diff --seeds 3,10,11 --push seal=$CASE/evidence/seal_only.diff --push mass=$CASE/evidence/mass_only.diff --scene "$F"
python3 $CASE/evidence/shelf_double.py sim/assets/fixtures/fridges/Refrigerator055/model.xml $CASE/evidence/shelf_double.txt
$PY $CASE/evidence/make_page.py $CASE $CASE/explanation.html
```
