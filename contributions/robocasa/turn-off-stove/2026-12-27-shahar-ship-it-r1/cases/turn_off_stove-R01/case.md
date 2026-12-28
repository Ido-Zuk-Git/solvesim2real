# turn_off_stove-R01

## id
turn_off_stove-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with robocasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes none, MuJoCo 3.3.1

## scene
turn_off_stove: a Panda arm follows a published human demonstration in closed loop and turns the knob of a lit burner off (key run: variant pretrain, seed 8)

## kind
wrong parameter

## claim
The simulated stove knobs stick to the robot's fingers as if glued (friction coefficient 100; real materials about 0.3 to 1.7), so grips that would slip off a real knob turn the burner off.

## bug_location
robocasa/models/fixtures/stove.py:46; robocasa/models/assets/fixtures/stoves/Stove068/model.xml (every knob_* body; the same in all 50 models of stoves/ and stovetops/)

## bug
Every knob collision geom carries friction 100 0.5 0.01, which wins against the finger pads' 2 because MuJoCo takes the larger value, and every knob joint of a stove carries an added inertia of 1 kg m2; Stove.__init__ loads both unchanged.

## parts
- P1 | sliding friction 100 on all 586 knob collision geoms | robocasa/models/assets/fixtures/stoves/Stove074/model.xml:90 | kept
- P2 | knob joint armature 1 kg m2 on stoves, 0.01 on stovetops; a real knob has about 0.00002 to 0.00015 (estimate); wrong, but alone it does not decide the key run (19.8 deg, success) | robocasa/models/assets/fixtures/stoves/Stove074/model.xml:88 | kept
- P3 | joint dry friction 0.75 N m (stoves), 1 N m (stovetops) | robocasa/models/assets/fixtures/stoves/Stove074/model.xml:88 | dropped: no source shows it is wrong; [S7] allows up to 1.5 N m
- P4 | torsional friction 0.5 m and rolling friction 0.01 m on the same geoms (lengths; the pad is 0.016 m wide) | robocasa/models/assets/fixtures/stoves/Stove074/model.xml:90 | kept, goes with P1; decides nothing alone (Scout: 0 of 10)

## demo_correction
When a stove is loaded (robocasa/models/fixtures/stove.py, Stove.__init__), each knob gets sliding friction 0.8 with priority (so 0.8 counts, not the larger of knob and finger), default twisting and rolling friction, and an added inertia of 0.0005 kg m2.
Only the bug: contact softness and dimension are set to what the finger pads' contacts had before, because priority would otherwise change them; the hand, the joint's dry friction and all else stay.
Only a demo: a real fix must settle the friction value, the finger-body contacts' softness (0.02 s before, 0.015 s now), and the same values on ovens and toasters.

## evidence
- key.mp4 | video | both | Q1,Q2 | the fingers hold the knob as is and slide off it when corrected (10.4 to 11.7 s, 4x slower)
- grip_as_is.json | measurement | as-is | Q1,Q4 | friction/normal force per finger: median 20.5, max 100; all turning torque comes from contacts above 1.71
- grip_corrected.json | measurement | corrected | Q2 | the same: at most 0.80; knob ends at 72.2 deg
- moment_as_is.json | measurement | as-is | Q1 | t = 10.8 s: normal forces 1.35 and 20.7 N, outward pull 274.6 N, torque 2.66 N m; the joint's balance closes to 0.001 N m
- slip_as_is.json | measurement | as-is | Q1 | finger 1 is at the friction limit of 100 in 37 % of its contacts and slides about 7 mm in the run; finger 2 is never at the limit
- slip_corrected.json | measurement | corrected | Q2 | the same: finger 1 is always at the limit of 0.8, finger 2 in 99 % of its contacts
- judge_mu1.2.md | measurement | both | Q3,Q8 | the Judge's runs on 30 other seeds: with friction 1.2, 9 results change
- moment_corrected.json | measurement | corrected | Q2 | the same instant, corrected run
- same_state.json | measurement | both | Q3,Q7 | same state and motor commands, the knob's contact changed: pull 274.6 N at 100, 78.2 N at 1.71 and 35.0 N at 0.8 (both with the contact settings of demo.diff); the coefficient 0.8 alone 34.5 N, those settings alone 274.6 N
- compare.json | measurement | both | Q3,Q7 | the compiled models differ only in the six knobs; the hand meets the oven door at 9.4 s with 426.5 N in both runs, and the door opens 3.4 deg only after the fingers slip
- coast.json | measurement | both | Q1,Q3 | a stove knob released at 52.8 deg/s coasts 31.2 deg with armature 1, 0.5 deg with 0.0005
- flips.md | measurement | both | Q8 | 9 of 30 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 60
- settle.md | measurement | both | Q3,Q8 | first-third runs with friction 0.8 and 1.2 and with a lower dry friction
- variants_seed8.md | measurement | both | Q3,Q7 | the key run with one thing changed at a time
- variants_seed8.txt | measurement | both | Q3,Q7 | the knob angle at the end of each of these runs
- variants_grip70.md | measurement | corrected | Q7 | ten seeds with a 70 N hand
- others/target_22.json | measurement | as-is | Q1,Q5 | another stove: 89 % of the finger contacts while the knob turns exceed 1.71
- others/target_26.json | measurement | as-is | Q1,Q5 | a stovetop: 80 %
- others/pretrain_12.json | measurement | as-is | Q1,Q5 | another stove: 57 %
- values.txt | code | none | Q4 | friction, armature and frictionloss of every knob in the 50 models

## why_problem
Fingers pressing with 1.35 N and 20.7 N pull the knob outward with 274.6 N without slipping off (evidence/moment_as_is.json): finger 1 carries 100 times its normal force and slides slowly (8.6 mm/s), finger 2 carries 7.7 times and holds (0.3 mm/s) (evidence/slip_as_is.json). At these normal forces, with a real coefficient of 0.8 the limit is 0.8 x 22.06 N = 17.6 N, with the best measured pad's 1.71 it is 37.7 N.
A stove knob released at 52.8 deg/s coasts on for 31 deg (evidence/coast.json), more than the 20 deg success window; with a real inertia it stops at once.

## why_reality
Rubber on steel 0.70 [S1]; rubber on dry surfaces 0.5 to 1.16 [S3]; twelve silicone finger pads on acrylic 0.36 to 1.71 at 12.5 N and 0.26 to 1.17 at 25 N, 6.10 for the best one at 1 N [S2].
estimate: knob inertia 0.000016 to 0.00014 kg m2, solid discs of 50 g and 25 mm radius to 200 g and 37.5 mm; the demo's 0.0005 is above both.
The real hand grasps with 30 to 70 N [S8]; the simulated one with at most 20 N.

## sources
- S1 | https://www.gortef.com.au/resources/tools/coefficient-of-friction-chart | rubber on steel row | 0.70 static / 0.60 kinetic
- S2 | https://www.eng.yale.edu/grablab/pubs/Leddy_RAL2020.pdf | Table II (12 silicone pads on acrylic) | static 0.36-1.71 at 12.5 N, 0.26-1.17 at 25 N, best pad 6.10 at 1 N
- S3 | https://www.engineeringtoolbox.com/friction-coefficients-d_778.html | friction table, rubber and polystyrene rows | rubber 0.5-1.16, polystyrene on steel 0.3-0.35
- S4 | https://github.com/robocasa/robocasa/pull/250 | description, section Please note | stove knobs have similar values (armature 1, friction 0.75), not changed there
- S5 | https://mujoco.readthedocs.io/en/3.3.1/modeling.html | Modeling, Contact parameters | higher priority wins, otherwise element-wise maximum; default 1 0.005 0.0001
- S6 | https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html | body/joint, armature | added inertia, usually a geared rotor
- S7 | https://patents.google.com/patent/WO2013104515A2/en | description and claims | about 0.5 N m between stages (example), below 2 N m, in particular at most 1.5 N m
- S8 | https://download.franka.de/documents/220010_Product%20Manual_Franka%20Hand_1.2_EN.pdf | technical data, Franka Hand | continuous grasping force 30-70 N

## strongest_objection
Correcting the friction only makes old demonstrations miss, and a stronger real hand (30 to 70 N) would hold the knob.
The demonstrations were recorded on the sticky knob, so a model trained on them learns those grips. With friction 0.8 and a 70 N hand the key run ends at 73.9 deg (failure), and 4 of 10 results change, against 4 of 10 with 20 N (evidence/variants_grip70.md).

## flips
9 of 30 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 60: flips

## alternatives
- intended or documented behavior | a stated reason for friction 100 or armature 1 | searched code, issues and pull requests of robocasa and robosuite (friction, knob, stove, armature): none; the open pull request 250 calls such joint values unrealistic for the sink and says the stove's are unchanged [S4]; MuJoCo's default is 1 [S5] | refuted
- an artifact of this scene's controller rather than the simulator | the impossible pull vanishes when no controller acts | same state and motor commands, one step: 274.6 N at 100, 35.0 N at 0.8 (same_state.json); the human demonstrator's own knob turned at the same time (log, demo_knob_angle) | refuted
- the real system would do the same | real pads that carry 7.7 to 100 times their normal force | best measured pad 1.71 at 12.5 N, 1.17 at 25 N [S2]; even 6.10 for the light finger allows only 43.6 N of 274.6 N | refuted
- 0.8 is too low | success with a grippier real pad | key run: 1.2 ends at 71.3 deg (failure), 1.7 at 68.4 deg (failure), the hand's own 2 and 1 without the knob's 100 at 73.9 deg (failure); with 1.2, 4 of 30 first-third results change, with 0.8, 12 of 30 (settle.md); on 30 seeds the case did not use, 9 of 30 with 1.2 (judge_mu1.2.md) | refuted
- the contact settings the correction carries along cause the change | a changed result with these settings and friction 100 | soft_only: 17.8 deg (success); 0 of 10 other results change (variants_seed8.txt, settle.md) | refuted
- the simulated hand is too weak | success with friction 0.8 and 70 N | 73.9 deg (failure); 4 of 10 results change with 70 N, 4 with 20 N | refuted
- the hand's contact with the oven door spoils the corrected run | a door contact that differs before the fingers slip | same first contact (9.434 s) and peak (426.5 N) in both runs; the door opens only once the fingers slip (compare.json) | refuted
- the joint's dry friction is too high (P3) | success with 0.2 N m | 83.6 deg (failure); 9 of 30 first-third results change instead of 12 (settle.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands; run in bash
CASE=pjl/cases/turn_off_stove-R01
export PJL_CAP_MODE=none MUJOCO_GL=cgl
$RUN --variant pretrain --seed 8 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --variant pretrain --seed 8 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles (not included) --t0 9.8 --t1 13.0 --slow 2 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam side --t0 10.2 --t1 11.72 --slow 4 --labels "as is" "corrected"
$PY $CASE/evidence/grip.py $CASE/runs/as_is $CASE/evidence/grip_as_is.json
$PY $CASE/evidence/grip.py $CASE/runs/corrected $CASE/evidence/grip_corrected.json
$PY $CASE/evidence/moment.py $CASE/runs/as_is 10.8 $CASE/evidence/moment_as_is.json
$PY $CASE/evidence/moment.py $CASE/runs/corrected 10.8 $CASE/evidence/moment_corrected.json
$PY $CASE/evidence/slip.py $CASE/runs/as_is 10.8 $CASE/evidence/slip_as_is.json
$PY $CASE/evidence/slip.py $CASE/runs/corrected 10.8 $CASE/evidence/slip_corrected.json
$PY $CASE/evidence/same_state.py $CASE/runs/as_is 10.8 $CASE/evidence/same_state.json
$PY $CASE/evidence/compare.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/compare.json
$PY $CASE/evidence/coast.py $CASE/evidence/coast.json
python3 $CASE/evidence/values.py > $CASE/evidence/values.txt
bash $CASE/evidence/flips.sh $CASE/runs/flips          # target 20-39, pretrain 10-19 (evidence/shift.py); about 20 min
cp $CASE/runs/flips/flips.md $CASE/evidence/flips.md
bash $CASE/evidence/others.sh $CASE/evidence/others
bash $CASE/evidence/variants.sh $CASE/runs/variants    # the key run, one change at a time; the 70 N hand on ten seeds
cp $CASE/runs/variants/seed8/pushes.md $CASE/evidence/variants_seed8.md; cp $CASE/runs/variants/grip70/pushes.md $CASE/evidence/variants_grip70.md
```
