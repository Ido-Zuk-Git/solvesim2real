# open_mixer-R01

## id
open_mixer-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with RoboCasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes none, MuJoCo 3.3.1

## scene
open_mixer: RoboCasa OpenStandMixerHead, a PandaOmron tilts the closed head of a stand mixer open

## kind
absent physics

## claim
In the simulator the robot just lifts the closed head of a stand mixer; on a real mixer with a release button a pin holds the head until the button is pressed, and nobody presses it here.

## title
The head lock of the stand mixer does nothing: a closed head lifts without its release button

## bug_location
sim/robocasa/robocasa/models/fixtures/stand_mixer.py:84; downloads/robocasa-assets/fixtures/stand_mixers/StandMixerNNN/model.xml (`button_head_lock_joint` and `head_joint`, no coupling; the 20 push-button models)

## bug
The button's state is stored in `_button_head_lock`, which nothing reads, and no model couples the button to the head's hinge, so the closed head is free from the start.

## parts
none

## demo_correction
robosuite/utils/binding_utils.py (MjSim), a stand-in because the cause is in RoboCasa: adds one MuJoCo joint equality (head angle = 0) per push-button mixer, active while the head is closed (< 0.01 rad) and the button is under half its travel.
Only the bug: a pin that exists and never holds leaves 7 of 7 runs bit-identical; the 5 lever models (hinge, or slide over 10 mm) are not touched.
Only a demo: a real fix belongs in RoboCasa's mixer class or model files, and must settle the lever models' starting state, the trigger point, and that buttons whose spring is weaker than their friction stay pressed.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 26, side camera, 2.6 to 6.2 s, real speed: at 5.0 s the head is at 52 deg as is and 0.005 deg corrected
- button_held.mp4 | video | corrected | Q3 | same seed with the pin and the button held in: the head opens as before
- flips.md | measurement | both | Q8 | flip test on unused seeds: 13 of 20 change, harmless 0 of 40
- controls.md | measurement | corrected | Q3,Q7 | pin with button held in: 0 of 7 fail; pin that never holds: 0 of 7 change, bit-identical
- settle.md | measurement | corrected | Q3 | first-third seeds used to settle the correction: this pin against the Scout's spring; press = button pressed for 0.2 s and let go (it springs back on seeds 3 and 6 and the pin holds again)
- measure.json | measurement | both | Q1,Q2,Q3 | head angle, button travel, hand and pin torque of runs as_is, corrected, held (seed 26)
- measure.py | code | none | Q1 | makes measure.json from the logs
- geometry.json | measurement | as-is | Q1 | lengths, mass, inertia and torque balance at 3.20 s (Figure 1)
- geometry.py | code | none | Q1 | makes geometry.json
- bare_models.json | measurement | as-is | Q3,Q4,Q7 | 25 of 25 models alone: no coupling; button pressed or not changes the head by less than 1e-12 deg in the 20 push-button models
- bare_models.py | code | none | Q3 | makes bare_models.json
- scaled_travel.json | measurement | none | Q6 | button joint of each model at its size in RoboCasa: 20 held by the correction, 5 levers left free
- scaled_travel.py | code | none | Q6 | makes scaled_travel.json
- buttons_test_kitchens.png | plot | as-is | Q5,Q6 | the six models of the test kitchens: five push buttons with a tilting-head picture, one lever (009)
- look_buttons.py | code | none | Q5 | makes the picture
- demo_button_use.txt | measurement | as-is | Q5,Q7 | 611 of 611 published demonstrations open the head, 0 press the button past half travel
- demo_button_use.py | code | none | Q5 | makes demo_button_use.txt
- controls/button_held.diff | code | none | Q3 | demo.diff plus a 5 N press held on the button from 0.6 s
- controls/pin_never_holds.diff | code | none | Q3 | demo.diff with the pin always off
- controls/button_tapped.diff | code | none | Q3 | demo.diff plus a 5 N press on the button from 0.6 to 0.8 s only
- controls/spring_instead_of_pin.diff | code | none | Q2 | the Scout's stand-in: a stiff spring on the head, on every model including the levers
- controls/hinge_up.diff | code | none | Q8 | harmless change: hinge friction + 5 %
- controls/hinge_down.diff | code | none | Q8 | harmless change: hinge friction - 5 %

## why_problem
As is, the head opens to 90 deg with the button at rest (-0.6 mm, its spring stop), from a hand torque of 3.7 N m (measure.json, seed 26).
Expected with a lock: closed. Corrected, 30 N m at 5.0 s (peak 70 N m) gives 0.005 deg (at most 0.009 deg).

## why_reality
Smeg: press the release button, hold it down and raise the head [S1]; Oster: the same [S3]; the pin sits by spring force in a recess of the head and precludes tilting [S2].
KitchenAid's lever type: the head should always be locked before use [S5]; lever models are not part of the claim.

## sources
- S1 | https://www.williams-sonoma.com/netstorage/pdf/SMEG-Stand-Mixer-SMF02-SMF03-SMF13-UL-FULL-REV.C-13-914778546-December-2018.pdf | section 2.2 "Button which releases the motor head to position it in one of its two possible configurations"; section 3.2 steps 2-3 "Press the release button (1). Hold down the button and raise the head (2)" | button must be held to raise the head
- S2 | https://patents.google.com/patent/US5782558 | description of FIGS. 7 and 10: "the locking pin 80 in its normal position is biased upwardly into a recess 94 contained within the mixer head" | principle of the lock
- S3 | https://caraudio.manualsonline.com/manuals/mfg/oster/fpstsm5101.html?p=4 | pages English-6 and -7: "While the button is depressed, hold the handle (1) and ease the head of the Stand Mixer back" | same for a second maker
- S4 | https://www.smeg.com/bn/products/SMF02BLUK | Logistic information: net weight 8.810 kg; 378 (490 with head up) x 402 x 221 mm; "Head tilt up mode: Button" | 8.81 kg, 0.40 m
- S5 | https://kitchenaid.co.uk/faq/mixer-head-locking-unlocking | "The motorhead should always be locked before you use the mixer" | lever type, normal state
- S6 | https://github.com/robocasa/robocasa | issues and pull requests searched for "mixer", "lock", "latch" (GitHub search API) and docs/ searched for "mixer": only pull request 251 (knob friction and inertia) mentions the mixer | not known, not documented as intended

## strongest_objection
Some mixers have a lever that can be left unlocked, and then the head simply lifts. True for 5 of the 25 models: they are left free, and all 7 such test runs still succeed.
The 20 others have a push button with a tilting-head picture and 0.8 to 8 mm of travel at the size used; the 13 changed runs are all of this kind. Which product each copies is not known.

## flips
13 of 20 results change (13 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips
pooled with target 0, 3, 4, 6, 9, 11: 18 of 26 results change (18 success to failure, 0 failure to success); a harmless change flips 0 of 52: flips
No open upstream pull request acts on the mixer's lock (S6), so none was applied.

## alternatives
- intended or documented behavior | a note that the lock is left out, or no lock modelled | none in docs, issues, pull requests [S6]; the class reads the button and stores it unused (stand_mixer.py:84); RoboCasa's kettle does link its button to its lid (electric_kettle.py:154) | refuted
- an artifact of this scene's controller rather than the simulator | human operators or no controller give another result | 611 of 611 human demonstrations open the head without the button (demo_button_use.txt); without any robot the button changes nothing (bare_models.json) | refuted
- the real system would do the same | real push-button heads lift without the button | manuals and patent say the button must be held [S1] [S2] [S3]; lever models excluded from the correction and unchanged (flips.md) | refuted
- the correction itself blocks the task | failures also with the button pressed, or with the pin inactive | button held in: 7 of 7 open; pin never holding: 7 of 7 bit-identical (controls.md) | refuted
- the scene flips at any small change | harmless changes flip results too | hinge friction 5 % up or down: 0 of 40 (flips.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/open_mixer-R01
$RUN --seed 26 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 26 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 26 --out $CASE/runs/held --base $CASE/base.diff --diff $CASE/evidence/controls/button_held.diff
$PY $CASE/evidence/measure.py $CASE/evidence/measure.json $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/held
$PY $CASE/evidence/geometry.py $CASE/evidence/geometry.json $CASE/runs/as_is $CASE/evidence/measure.json
$PY $CASE/evidence/bare_models.py $CASE/evidence/bare_models.json
$PY $CASE/evidence/look_buttons.py $CASE/evidence/buttons_test_kitchens.png StandMixer004 StandMixer006 StandMixer007 StandMixer009 StandMixer012 StandMixer015
$PY $CASE/evidence/demo_button_use.py $CASE/evidence/demo_button_use.txt
PYTHONPATH=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['export']+':'+d['companions'][0]['export'])" $CASE/runs/as_is/run.json) $PY $CASE/evidence/scaled_travel.py $CASE/evidence/scaled_travel.json
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam side --t0 2.6 --t1 6.2 --slow 1 --fps 25 --labels "as is" "corrected"
ffmpeg -y -loglevel error -ss 2.4 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$VIDEO $CASE/runs/held --out $CASE/evidence/button_held.mp4 --cam side --t0 2.6 --t1 6.2 --fps 25 --labels "pin + button held"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 2 --t1 6.5 --fps 10 --labels "as is" "corrected"
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/evidence/controls/hinge_up.diff --harmless $CASE/evidence/controls/hinge_down.diff --scene "target=python3 sim/tools/run.py@20-39" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@35-69"
grep -v 'taken from earlier tests' $CASE/runs/flips/flips.md > $CASE/evidence/flips.md
python3 pjl/flip.py --out $CASE/runs/controls --base $CASE/base.diff --push button_held=$CASE/evidence/controls/button_held.diff --push pin_never_holds=$CASE/evidence/controls/pin_never_holds.diff --seeds 21-26,29 --scene "target=python3 sim/tools/run.py"
grep -v 'taken from earlier tests' $CASE/runs/controls/pushes.md > $CASE/evidence/controls.md
python3 pjl/flip.py --out $CASE/runs/settle --base $CASE/base.diff --push lock=$CASE/demo.diff --push spring=$CASE/evidence/controls/spring_instead_of_pin.diff --push press=$CASE/evidence/controls/button_tapped.diff --push free=$CASE/evidence/controls/pin_never_holds.diff --seeds 0,3,4,6,9,11 --scene "target=python3 sim/tools/run.py"
grep -v 'taken from earlier tests' $CASE/runs/settle/pushes.md > $CASE/evidence/settle.md
```
