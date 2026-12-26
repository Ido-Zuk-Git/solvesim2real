# open_drawer-R01

## id
open_drawer-R01

## simulator
robocasa 1.0.1 (commit 8471065f52d0) on robosuite 1.5.2 (commit 5ce6643f3092), pinned together as f98793181b87 + approved fixes none, MuJoCo 3.3.1

## scene
RoboCasa OpenDrawer with the PandaOmron: open a closed kitchen drawer by its handle; kitchens and hand paths from the benchmark's human demonstrations

## kind
absent physics

## claim
A closed kitchen drawer in the simulator has nothing that holds it shut, so one fingertip drags it open with about 0.5 N; real drawers take about 15 N to start, and that finger would slip off.

## bug_location
robocasa/robocasa/models/assets/fixtures/cabinets/drawer.xml:24; robocasa/robocasa/models/fixtures/cabinets.py:855

## bug
The drawer's slide joint has only viscous damping (10 N s/m): no detent, self-closing spring or other force resists opening from the closed position.

## parts
- P1 | no dry friction in the slide joint | robocasa/robocasa/models/assets/fixtures/cabinets/drawer.xml:24 | dropped: the damping already gives 2.0-2.3 N at the demonstrators' 0.2-0.23 m/s, inside the measured running resistance of 0.5-4.8 N [S1, S3]
- P2 | no detent or self-closing pull over the first centimetres | robocasa/robocasa/models/assets/fixtures/cabinets/drawer.xml:24 | kept
- P3 | the moving drawer weighs only 0.92 kg | robocasa/robocasa/models/assets/fixtures/cabinets/drawer.xml:25 | dropped: panels of 5 kg instead of 0.2 kg flipped 0 of 10 (SCENE.md (not included), Scene check); no real weight was looked up

## demo_correction
Adds a constant 14.6 N pull towards closed while a drawer is open by less than 36 mm (Drawer.apply_closing_force, robocasa/robocasa/models/fixtures/cabinets.py:1008), applied at every physics step from Kitchen._pre_action (robocasa/robocasa/environments/kitchen/kitchen.py:1476).
Only the bug: damping, masses, contacts, hand and controller are untouched; the force depends on position only, so it adds no energy over a cycle.
Only a demo: one value for all drawers; a real fix has to choose the force per drawer, cover cabinet doors, and may belong in the model file.

## evidence
- key.mp4 | video | both | Q1,Q2,Q8 | seed 14, handle camera, 8.3-10.8 s at half speed: from 8.9 s the left drawer follows one finger; right, the finger slips off and the drawer stays shut
- forces_as_is.json | measurement | as-is | Q1,Q3 | drawer opens 364 mm; mean pull 0.51 N, at most 1.39 N over the first 36 mm; one finger in 125 of 126 samples
- forces_corrected.json | measurement | corrected | Q2,Q3 | 13.07 N at 8.90 s with friction at its limit; every physics step: at most 13.68 N at 8.91 s, no contact after 9.05 s (numbers.json); drawer closed
- geometry_corrected.json | measurement | corrected | Q3 | contact at 8.90 s: normal 22.76 N, friction 22.76 N, pull along the slide 13.07 N; the finger slides partly sideways, straight outward the same press would give about 18 N
- numbers.json | measurement | both | Q1,Q3,Q8 | averages, force balance (1.67 N against 1.58 N), work 0.020 J, flip counts by group
- flips.md | measurement | both | Q8 | 11 of 48 results change (11 success to failure, 0 failure to success); a harmless change flips 0 of 96: flips
- flips_middle.md | measurement | both | Q8 | the planned test, seeds 12-23 only: 2 of 24 results change (2 success to failure, 0 failure to success); a harmless change flips 0 of 48: unclear
- variants.md | measurement | both | Q7,Q8 | closing pull 8, 14.6, 25 N and a 15 mm detent: 3, 4, 5, 4 of 10 lost
- low.md | measurement | both | Q7,Q8 | closing pull 5 N: 1 of 10 lost
- hand.md | measurement | both | Q7,Q8 | 24 kitchens: closing pull 6 lost, realistic hand alone 3, both 4
- first36.json | measurement | both | Q7 | seed 14 with a realistic hand: mean pull 0.54 N without and 15.14 N with the closing pull; the drawer opens in both
- one_finger.json | measurement | as-is | Q5,Q6 | 33 of the benchmark's 102 human demonstrations pull with one finger closed and the other over 15 mm away
- replay_as_is.json | measurement | as-is | Q6 | recorded commands without the scene's controller: 10 of 10 kitchens succeed
- replay_corrected.json | measurement | corrected | Q6 | the same with the closing pull: 7 of 10 succeed

## why_problem
Simulated: 0.51 N on average opens the first 36 mm, and 0 N resists at rest (forces_as_is.json; damping 10, frictionloss 0, stiffness 0 in the compiled model).
Expected: 14.6 N to start [S1], 0.53 J over 36 mm instead of 0.020 J (numbers.json).

## why_reality
58 recorded drawer openings peak at 14.6 N (median; P10 5.9, P90 26.9), two kitchen drawers at 20.0 and 23.2 N [S1]; 14 other drawers start at about 2-20 N [S2].
Soft-closing runners are specified at 25 N +- 5 N [S4] and 23.5-33.3 N [S5]; a detent breaks out at 34-39 N, then runs at 0.5-2.0 N [S3].
The closing unit acts over the last 36 mm [S6] or 45 mm [S4].

## sources
- S1 | https://arxiv.org/pdf/2611.32967 | VidForce, Table 16 (drawer opening, n = 58: median peak 14.6 N, P10 5.9, P90 26.9), Table 46 (kitchen drawers 20.0 and 23.2 N), Figure 12 (running resistance of the two kitchen drawers 2.3 and 4.8 N) | 14.6 N; 20.0 and 23.2 N; 2.3 and 4.8 N
- S2 | https://repository.gatech.edu/server/api/core/bitstreams/e7b1b3b4-7005-4829-a211-25e05058bb17/content | Jain et al. 2010, A Survey of Trajectories and Forces that Open Doors and Drawers, Fig. 7 right (14 drawers, range read by eye) and p. 5 (“The maximum force required to start opening any drawer in our dataset was around 20N”) | 2-20 N, 10 of 14 below about 9 N
- S3 | https://patents.google.com/patent/US7946667B2/en | US 7946667 B2, description: break-out force 34 to 39 N for a drawer on a pair of 16 inch Accuride slides with detents, then 0.5 to 2.0 N over its 28 cm of travel; spring scale | 34-39 N; 0.5-2.0 N
- S4 | https://nonprod.docs.rs-online.com/9d13/0900766b813df9e6.pdf | Accuride DZ5321EC data sheet, DZ635xx feature list on the page: opening pull force 25 N ± 5 N, soft close on the last 45 mm | 25 ± 5 N; 45 mm
- S5 | https://zoro.com/static/cms/enhanced_pdf/Custom%20Service%20Hardware%20LLC_39.1145xxSpecxx3c8b1a.pdf | Custom Service Hardware 1145 soft-closing slide (application: kitchen cabinets), pull force per drawer 2.4-3.4 kg for 12-22 inch | 23.5-33.3 N (kg × 9.81)
- S6 | https://tw.c.misumi-ec.com/book/SUG1_TIW_01/pdf/0556.pdf | Sugatsune ESR4670 catalogue page 556: soft-closes at 36 mm from the closed position for slide length 400 mm or above | 36 mm
- S7 | https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html | MuJoCo 3.3.1 XML reference, joint attributes damping (“simply a force linear in velocity”) and frictionloss (default 0) | meaning of damping
- S8 | https://github.com/robocasa/robocasa/issues | RoboCasa and robosuite issues and pull requests, keyword searches drawer, damping, friction (the long robosuite lists read in part), and https://robocasa.ai/docs/build/html/assets/fixtures.html: nothing on drawer forces | not known, not documented
- S9 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | Franka Hand product manual R50010 v1.2, technical data: continuous grasping force 30-70 N, travel speed 50 mm/s per finger | 70 N in all, 35 N per finger

## strongest_objection
The results change mainly because the simulated hand is weak: with coupled fingers at 35 N each [S9], the closing pull costs 4 of 24 kitchens and that hand alone 3, against 6 with the hand as shipped (hand.md). The planned middle-third test alone was unclear (2 of 24).
Answer: the drawer's error does not depend on the hand (that hand still opens it with 0.54 N, first36.json); in the simulator as shipped it changes 7 of 38 results on pairs not used to settle the correction, harmless changes 0 of 76.

## flips
11 of 48 results change (11 success to failure, 0 failure to success); a harmless change flips 0 of 96: flips
(seeds 0-23 of both scenes. The planned test on the middle third gave: 2 of 24 results change (2 success to failure, 0 failure to success); a harmless change flips 0 of 48: unclear; so the first third was added, of which seeds 0-9 of the default scene had been used to compare four corrections.)

## alternatives
- intended or documented behavior | a comment, document or issue saying drawers are made easy on purpose | none in drawer.xml or class Drawer, in the fixtures documentation, or in the issues and pull requests searched [S8] | refuted
- an artifact of this scene's controller rather than the simulator | one-finger pulls only here; no effect without the controller | 33 of 102 benchmark demonstrations pull with one finger (one_finger.json); recorded commands played back open loop: 10 of 10 succeed as is, 7 of 10 corrected (replay_*.json) | refuted
- the real system would do the same | real closed drawers starting at about 0.5 N | measured or specified starting forces are 2-39 N [S1-S5] | refuted
- only an exaggerated force changes results | no lost results with values below the median of 14.6 N | 5, 8, 14.6, 25 N: 1, 3, 4, 5 of 10 lost (low.md, variants.md) | refuted
- the chosen shape or distance decides | no lost results with a short detent | falling to zero over 15 mm: 4 of 10 lost (variants.md) | refuted
- any small change flips this scene | flips with damping 5 % up or down | 0 of 96 (flips.md) | refuted
- the light opening comes from the hand's model | a normal opening force with coupled fingers at 35 N each | still 0.54 N mean over the first 36 mm, seed 14 (first36.json) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands. One simulation at a time.
CASE=pjl/cases/open_drawer-R01; EV=$CASE/evidence; export PJL_CAP_SWAP=0M
R2='--scene "scene=python3 sim/tools/run.py" --scene "respawn=python3 sim/tools/run.py --variant respawn"'
$RUN --seed 14 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 14 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $EV/angles --t0 7.5 --t1 11.5 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $EV/key.mp4 --cam handle --t0 8.3 --t1 10.8 --slow 2 --labels "as is" "corrected"
ffmpeg -v error -y -ss 4.4 -i $EV/key.mp4 -frames:v 1 $EV/key_poster.png
$PY $EV/measure.py $CASE/runs/as_is $EV/forces_as_is.json
$PY $EV/measure.py $CASE/runs/corrected $EV/forces_corrected.json
$PY $EV/geometry.py $CASE/runs/corrected $EV/geometry_corrected.json 8.9 8.94 8.98
# flip tests: the planned one, then with the first third added (flips.md and flips_middle.md are copies of their flips.md)
eval python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $EV/harmless/damp_up.diff --harmless $EV/harmless/damp_down.diff --seeds 12-23 --jobs 1 $R2
eval python3 pjl/flip.py --out $CASE/runs/flips_all --all --base $CASE/base.diff --fix $CASE/demo.diff --harmless $EV/harmless/damp_up.diff --harmless $EV/harmless/damp_down.diff --seeds 0-23 --jobs 1 $R2
$PY $EV/measure.py $CASE/runs/corrected $CASE/runs/full_corrected.json 0 0 1 1
$PY $EV/summary.py $EV/forces_as_is.json $EV/forces_corrected.json $CASE/runs/flips_all/flips.json $CASE/runs/flips/flips.json $EV/numbers.json $CASE/runs/full_corrected.json
# other sizes and shapes (variants.md, low.md), and the realistic hand (hand.md): copies of the pushes.md written
python3 pjl/flip.py --out $CASE/runs/push1 --base $CASE/base.diff --push median=$CASE/demo.diff --push weak=$EV/variants/weak.diff --push softclose=$EV/variants/softclose.diff --push detent=$EV/variants/detent.diff --seeds 0-9 --jobs 1
python3 pjl/flip.py --out $CASE/runs/low --base $CASE/base.diff --push low=$EV/variants/low.diff --seeds 0-9 --jobs 1
python3 pjl/flip.py --out $CASE/runs/hand_all --base $CASE/base.diff --push demo=$CASE/demo.diff --push hand=$EV/hand.diff --push hand_and_demo=$EV/hand_and_demo.diff --seeds 0-23 --jobs 1
for h in hand hand_and_demo; do $RUN --seed 14 --out $CASE/runs/probe/s14_$h --base $CASE/base.diff --diff $EV/$h.diff; $PY $EV/measure.py $CASE/runs/probe/s14_$h $EV/forces_$h.json; done
python3 $EV/first36.py $EV/first36.json $EV/forces_as_is.json $EV/forces_corrected.json $EV/forces_hand.json $EV/forces_hand_and_demo.json
# the benchmark's demonstrations: finger openings, and their recorded commands played back without the scene's controller
$PY $EV/one_finger.py $EV/one_finger.json
CAP=1700M pjl/capped.sh $PY $EV/replay.py $CASE/runs/as_is/run.json $EV/replay_as_is.json 0 1 2 3 4 5 6 7 8 9
CAP=1700M pjl/capped.sh $PY $EV/replay.py $CASE/runs/corrected/run.json $EV/replay_corrected.json 0 1 2 3 4 5 6 7 8 9
```
