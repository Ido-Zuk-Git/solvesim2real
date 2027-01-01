# table_wipe-R01

## id
table_wipe-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
table_wipe: a Panda arm wipes 100 marks off a whiteboard table with an eraser pad (robosuite Wipe, 25 s limit)

## kind
wrong parameter

## claim
The simulated eraser slides over the whiteboard with friction 0.03, like ice on steel; a real robot wiping a real whiteboard gave about 0.95 (estimated from its joint torques), and with that value the same robot program sticks or creeps and no longer wipes the board clean.

## title
The whiteboard eraser slides with about one thirtieth of the friction estimated on a real whiteboard

## bug_location
robosuite/environments/manipulation/wipe.py:24; robosuite/models/assets/grippers/wiping_gripper.xml:9

## bug
The table's sliding friction is hard-coded to 0.03 (the pad's to 0.001); the engine uses the larger, 0.03, about 32 times below the 0.95 estimated on a real board.

## parts
- P1 | table sliding friction 0.03, the value that acts | robosuite/environments/manipulation/wipe.py:24 | kept
- P2 | pad sliding friction 0.001 on every pad geom | robosuite/models/assets/grippers/wiping_gripper.xml:9 | dropped: it never acts while the table's value is larger; 0.02 instead leaves 20 of 20 runs bit-identical (probes.md)

## demo_correction
Changes one number: the table's sliding friction in DEFAULT_WIPE_CONFIG, 0.03 to 0.95 (robosuite/environments/manipulation/wipe.py:24); torsional and rolling values stay.
Only the bug: only the pad touches this table in the runs, and the engine takes the larger of the two values, so nothing else changes.
Only a demo: 0.95 is one stroke at 5.9 N, estimated from joint torques; a real fix must settle the value or range (0.06 to 0.95 stated in the sources, S3 trained on 0.1 to 1.0), and whether it belongs to the pad or the table.

## evidence
- key.mp4 | video | both | Q1,Q2 | from above, 1.5-11.5 s, real time: as is the pad follows the line (31 marks left at 11.5 s); corrected it stays where it landed (79 left)
- forces_as_is.json | measurement | as-is | Q1,Q3 | seed 2, medians while wiping: press 13.4 N, drag 0.40 N (ratio 0.03), path 351 mm
- forces_corrected.json | measurement | corrected | Q2,Q3 | seed 2, medians: press 46.6 N, friction 28.5 N (ratio 0.61, below 0.95: stuck), push of the controller 29.2 N, path 1.8 mm
- forces_as_is.csv | measurement | as-is | Q3 | the same quantities every 0.1 s
- forces_corrected.csv | measurement | corrected | Q3 | the same quantities every 0.1 s
- slide_log.csv | measurement | none | Q2,Q5 | the real robot's normal and friction force over a 100 mm wipe, read from the figure of S1: 5.91 N, 5.61 N, ratio 0.95
- flips.md | measurement | both | Q8 | unused seeds, both layouts: 20 of 20 flip, harmless 1 of 40
- flips_pooled.md | measurement | both | Q8 | the same with the Scout's seeds added
- flips_paces.md | measurement | both | Q7,Q8 | three other paces, unused seeds: 26 of 30 flip, harmless 0 of 60
- flips_mu039.md | measurement | both | Q5,Q8 | coefficient 0.39 [S5, search excerpt, conditions unknown], unused seeds: 12 of 20 results change (12 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
- flips_pr878.md | measurement | both | Q3,Q8 | on top of open pull request 878: 15 of 20 results change (15 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips
- flips_pr878_pace.md | measurement | both | Q3,Q8 | the same base at the faster pace 5 / 12 mm: 10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips
- threshold.md | measurement | both | Q5,Q7,Q8 | seeds not used to choose the correction, coefficients 0.12, 0.21, 0.39, 0.6, 0.7, 0.8, 0.95: scene's program 5, 7, 12, 17, 20, 20, 20 of 20 fail; three faster programs 0, 0, 0, 0, 12, 17, 26 of 30; three light-press programs 0, 0, 0, 0, 0, 0, 12 of 30
- threshold.svg (figures/) | plot | both | Q5,Q7 | the same as a figure
- stick_or_creep.md | measurement | corrected | Q2,Q3 | the 20 corrected test runs: 18 stick, 1 creeps, 1 alternates between the two; all time out
- probes.md | measurement | both | Q3,Q7 | coefficients 0.39 and 1.0, pad value alone, lighter presses, and a program with press control (10 of 10 succeed with either friction)
- observations.txt | log | as-is | Q6,Q7 | what the environment gives a policy: no force, only a contact flag; compiled friction 0.03 and 0.001
- measure.py | code | none | Q3 | press, friction and controller push from a log
- read_slide_log.py | code | none | Q2 | reads the curves of the figure of S1
- figures.py | code | none | Q5 | the figures of explanation.html from the logs
- observations.py | code | none | Q6 | writes observations.txt
- threshold.py | code | none | Q7 | table and figure of runs lost against the coefficient
- stick_or_creep.py | code | none | Q3 | runs the corrected scene with the log and classifies how each run fails
- collect.py | code | none | Q7 | joins the probe tables
- paces/force6/run.py | code | none | Q7 | the scene's program with press control near 6 N (the other folders in paces/: other press and move offsets)

## why_problem
Friction / press is 0.03 in the simulation (0.40 N at 13.4 N, forces_as_is.json); at 0.95 it would be 12.7 N, 32 times more, whatever the press.
The program pushes the resting pad with 29.2 N along the table (forces_corrected.json): friction 0.03 can hold 1.40 N, 0.95 can hold 44.3 N.
So the simulated pad glides and the board is wiped; at 0.95 the pad of seed 2 sticks (shown for coefficients above 29.2/46.6 = 0.63 only).
Of the 20 corrected test runs 18 stick, 1 creeps, 1 alternates between the two (stick_or_creep.md). A sliding pad creeps because its steady speed is where push minus braking equals friction, and the controller brakes in proportion to speed.

## why_reality
A Franka FR3 wiping a real whiteboard with an eraser: 5.61 N of friction at 5.91 N, coefficient 0.95 [S1], an estimate from joint torques.
S1 states that the zero of this estimate "shifts by a few newtons with the approach direction, joint friction in motion, and the wrist angle" and that filtering cannot remove it; they reset it at rest. 2 N in the friction force gives 0.61 to 1.29 (3.61/5.91, 7.61/5.91), 3 N gives 0.44 to 1.46.
Stated with unknown conditions: 0.39 [S5, search excerpt only], 0.21 [S10]. Against the claim: 0.06 to 0.12 for porcelain, a design input without a test [S9]; still 2 to 4 times 0.03.
Felt on steel 0.22 [S7]; 0.03 is the tabulated value of ice on steel, and PTFE on PTFE has 0.04 [S6].
A sim-to-real study of whiteboard wiping sampled 0.1 to 1.0 [S3].

## sources
- S1 | https://arxiv.org/html/2611.21099v1 | ForceHarness: Figure A4(c), its vector curves and caption ("gives a friction coefficient near one"); Sec. 5.1 (Franka FR3, no wrist sensor, force from joint torques); supplement Sec. I, "Force estimate": "its zero shifts by a few newtons with the approach direction, joint friction in motion, and the wrist angle. Filtering cannot remove such an offset"; Table 3 (whiteboard: a language model choosing tool calls, 1/10 without the force tools, 8/10 with) | 0.95 (5.61 N / 5.91 N), an estimate
- S2 | https://robosuite.ai/docs/modules/environments.html | "Table Wiping" (read in the clone, docs/modules/environments.md:233-239): "a whiteboard surface", "a whiteboard eraser mounted on its hand" | whiteboard and eraser
- S3 | https://ar5iv.labs.arxiv.org/html/1906.08880 | VICES, surface wiping: tool like "a scrubber or a whiteboard eraser", table friction sampled uniformly between 0.1 and 1.0; trained policy wiped a real whiteboard in 8 of 10 trials, "does not use any direct force sensing", success if more than 3/4 of the painted line is wiped | 0.1 to 1.0; 8 of 10
- S4 | https://mujoco.readthedocs.io/en/3.9.0/modeling.html | "Contact parameters": with equal priority the element-wise maximum of the two geoms' friction is used | max rule
- S5 | https://courses.grainger.illinois.edu/ece445/getfile.asp?id=8440 | Univ. of Illinois ECE 445 design review, "Smart Black/Whiteboard Cleaning System": 4.5 N friction at 11.5 N, 10 x 12.5 cm eraser. Read ONLY as a search-engine excerpt (2026-12-29); the file returned 404; board type and method not stated | 0.39
- S6 | https://www.engineeringtoolbox.com/friction-coefficients-d_778.html | table: ice on steel 0.03; PTFE on PTFE 0.04; clean dry wood on wood 0.25-0.5 | 0.03, 0.04
- S7 | https://www.roymech.co.uk/Useful_Tables/Drive/Brake_Clutch_mat.html | table of friction materials: felt on cast iron or steel, wet 0.18, dry 0.22 | 0.22
- S8 | https://github.com/ARISE-Initiative/robosuite/pull/878 | open pull request: Franka's inertials and rotor inertia for the Panda; its diff was applied | base of flips_pr878.md
- S9 | https://repository.ui.edu.ng/server/api/core/bitstreams/868c64ee-63ec-402d-91f3-c76e2d59067e/content | "Preliminary Design of an Automated White Board Cleaner": takes "between 0.06 0.12" for porcelain as a design input; no measurement of an eraser | 0.06 to 0.12 (the lowest stated value; little weight, no test)
- S10 | https://www.nathan-sun-portolio.com/wiper | WIPER, whiteboard-erasing robot, "Friction & Magnetic Suction Validation": "Friction testing determined: μ≈0.21", used as F_friction = μ F_magnetic; surfaces and method not stated | 0.21

## strongest_objection
A program that measures its press and holds it near 6 N wipes the board with either friction (10 of 10 each, probes.md), so the flips need a program that pushes without force feedback.
Answer: that is what this task trains: its observations hold no force (observations.txt). A trained policy without direct force sensing did wipe a real whiteboard in 8 of 10 trials [S3], after training with friction 0.1 to 1.0: such a program can work when trained with realistic friction, so the claim is about training with 0.03. (S1's 1 of 10 without force is a language model choosing tool calls, not a trained policy.)
0.95 is one stroke at 5.9 N, estimated from joint torques with an error of a few newtons. If the real value is 0.6 or less, the three faster programs do not fail; the scene's own slower one loses 5, 7, 12, 17, 20, 20, 20 of 20 runs at 0.12, 0.21, 0.39, 0.6, 0.7, 0.8, 0.95; three faster programs lose none of 30 up to 0.6, then 12, 17, 26, and three light-press programs none of 30 up to 0.8, then 12 (threshold.md). One design paper assumes 0.06-0.12 [S9], still 2 to 4 times the simulator's.

## flips
20 of 20 results change (20 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
pooled with panda seeds 1,4,6,7,8,11,13,14,24,31 and two_lines seeds 1,2,4,5,6,9,16,22,26,29 (used by the Scout and to settle the correction): 40 of 40 results change (40 success to failure, 0 failure to success); a harmless change flips 1 of 80: flips
other paces, unused seeds: 26 of 30 results change (26 success to failure, 0 failure to success); a harmless change flips 0 of 60: flips
friction 0.39 instead of 0.95, unused seeds: 12 of 20 results change (12 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
with https://github.com/ARISE-Initiative/robosuite/pull/878 applied: 15 of 20 results change (15 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips
with the same pull request, pace press 5 mm / move 12 mm: 10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips

## alternatives
- intended or documented behavior | a stated reason for a nearly frictionless board | the documentation says whiteboard and whiteboard eraser [S2]; 0.00001 became 0.03 in commit af9ecd74 "tune wipe env" with no source; it is a default setting (table_friction), but the benchmark runs the default | refuted
- an artifact of this scene's controller rather than the simulator | other programs unaffected | by coefficient (threshold.md): the scene's program loses runs from 0.12 up; three faster programs only from 0.7 up (12 of 30; 26 of 30 at 0.95, also flips_paces.md); three light-press programs lose none of 30 up to 0.8 and 12 at 0.95. With press control none of 10 flips, but the task gives a policy no force reading (observations.txt) | refuted near 0.95 (all seven programs without press control lose runs); at 0.6 and below only the scene's own program does, so there the alternative stands for the six others
- the real system would do the same | real coefficients near 0.03 | none found: 0.95 [S1, estimate], 0.39 [S5] and 0.21 [S10] with unknown conditions, felt on steel 0.22 [S7], 0.06 to 0.12 assumed without a test [S9] | refuted for 0.03; the exact real value is open
- the corrected scene is impossible, so any program would fail | failure also with press control | 10 of 10 succeed at 0.95 with press control (probes.md) | refuted
- the scene flips at any touch | a 5 % change of the same number flips as much | 1 of 40 (flips.md) | refuted
- the arm model's known wrong inertias cause it | no flips with pull request 878 applied | 15 of 20 results change (15 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips (flips_pr878.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/table_wipe-R01
D=$CASE/evidence/diffs
P=2,3,9,12,16,22,27,30,33,35
T=7,11,12,18,19,21,24,25,27,28
P1=1,4,6,7,8,11,13,14,24,31
T1=1,2,4,5,6,9,16,22,26,29
H="--harmless $D/harmless_up.diff --harmless $D/harmless_down.diff"
$RUN --seed 2 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 2 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected" --t0 1.5 --t1 11.5
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam top --t0 1.5 --t1 11.5 --labels "as is" "corrected"
ffmpeg -v error -y -ss 7 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$PY $CASE/evidence/measure.py $CASE/runs/as_is $CASE/evidence/forces_as_is.csv > $CASE/evidence/forces_as_is.json
$PY $CASE/evidence/measure.py $CASE/runs/corrected $CASE/evidence/forces_corrected.csv > $CASE/evidence/forces_corrected.json
curl -sL -o $CASE/runs/slide.svg https://arxiv.org/html/2611.21099v1/prim_slide_log.svg
python3 $CASE/evidence/read_slide_log.py $CASE/runs/slide.svg $CASE/evidence/slide_log.csv
$PY $CASE/evidence/figures.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/slide_log.csv $CASE/evidence/figures
$PY $CASE/evidence/observations.py $(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['export'])" $CASE/runs/as_is/run.json) $CASE/evidence/observations.txt
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff $H --all --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
cp $CASE/runs/flips/flips.md $CASE/evidence/flips.md
python3 pjl/flip.py --out $CASE/runs/flips_pooled --base $CASE/base.diff --fix $CASE/demo.diff $H --all --scene "scene=$RUN@$P1,$P" --scene "two_lines=$RUN --variant two_lines@$T1,$T"
cp $CASE/runs/flips_pooled/flips.md $CASE/evidence/flips_pooled.md
python3 pjl/flip.py --out $CASE/runs/flips_paces --base $CASE/base.diff --fix $CASE/demo.diff $H --all --scene "press4_move10=$RUN --case-dir $CASE/evidence/paces/p04_10@$P" --scene "press5_move12=$RUN --case-dir $CASE/evidence/paces/p05_12@$P" --scene "press6_move30=$RUN --case-dir $CASE/evidence/paces/p06_30@$P"
cp $CASE/runs/flips_paces/flips.md $CASE/evidence/flips_paces.md
python3 pjl/flip.py --out $CASE/runs/flips_mu039 --base $CASE/base.diff --fix $D/mu_0.39.diff $H --all --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
cp $CASE/runs/flips_mu039/flips.md $CASE/evidence/flips_mu039.md
python3 pjl/flip.py --out $CASE/runs/flips_pr878 --base $D/pr878.diff --fix $CASE/demo.diff $H --all --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
cp $CASE/runs/flips_pr878/flips.md $CASE/evidence/flips_pr878.md
python3 pjl/flip.py --out $CASE/runs/flips_pr878_pace --base $D/pr878.diff --fix $CASE/demo.diff $H --all --scene "press5_move12=$RUN --case-dir $CASE/evidence/paces/p05_12@$P"
cp $CASE/runs/flips_pr878_pace/flips.md $CASE/evidence/flips_pr878_pace.md
python3 pjl/flip.py --out $CASE/runs/probe_mu --base $CASE/base.diff --push mu039=$D/mu_0.39.diff --push mu100=$D/mu_1.0.diff --push pad002=$D/pad_only_0.02.diff --scene "scene=$RUN@$P1" --scene "two_lines=$RUN --variant two_lines@$T1"
python3 pjl/flip.py --out $CASE/runs/probe_paces --base $CASE/base.diff --push mu039=$D/mu_0.39.diff --push mu100=$D/mu_1.0.diff --scene "press4_move10=$RUN --case-dir $CASE/evidence/paces/p04_10@$P1" --scene "press5_move12=$RUN --case-dir $CASE/evidence/paces/p05_12@$P1" --scene "press6_move30=$RUN --case-dir $CASE/evidence/paces/p06_30@$P1"
python3 pjl/flip.py --out $CASE/runs/probe_light --base $CASE/base.diff --push mu095=$CASE/demo.diff --scene "press1_move20=$RUN --case-dir $CASE/evidence/paces/p01_20@1,4,6,7,8,11" --scene "press2_move30=$RUN --case-dir $CASE/evidence/paces/p02_30@1,4,6,7,8,11" --scene "press3_move50=$RUN --case-dir $CASE/evidence/paces/p03_50@1,4,6,7,8,11"
python3 pjl/flip.py --out $CASE/runs/probe_force6 --base $CASE/base.diff --push mu095=$CASE/demo.diff --scene "force6=$RUN --case-dir $CASE/evidence/paces/force6@$P"
PU="--push mu012=$D/mu_0.12.diff --push mu021=$D/mu_0.21.diff --push mu039=$D/mu_0.39.diff --push mu060=$D/mu_0.6.diff --push mu070=$D/mu_0.7.diff --push mu080=$D/mu_0.8.diff --push mu095=$CASE/demo.diff"
python3 pjl/flip.py --out $CASE/runs/sweep_scene --base $CASE/base.diff $PU --scene "scene=$RUN@$P" --scene "two_lines=$RUN --variant two_lines@$T"
python3 pjl/flip.py --out $CASE/runs/sweep_paces --base $CASE/base.diff $PU --scene "press4_move10=$RUN --case-dir $CASE/evidence/paces/p04_10@$P" --scene "press5_move12=$RUN --case-dir $CASE/evidence/paces/p05_12@$P" --scene "press6_move30=$RUN --case-dir $CASE/evidence/paces/p06_30@$P"
python3 pjl/flip.py --out $CASE/runs/sweep_light --base $CASE/base.diff $PU --scene "press1_move20=$RUN --case-dir $CASE/evidence/paces/p01_20@$P" --scene "press2_move30=$RUN --case-dir $CASE/evidence/paces/p02_30@$P" --scene "press3_move50=$RUN --case-dir $CASE/evidence/paces/p03_50@$P"
python3 $CASE/evidence/threshold.py $CASE/evidence/threshold.md $CASE/evidence/figures/threshold.svg "scene's own goal (7 mm ahead, 5 down)=$CASE/runs/sweep_scene" "three faster programs=$CASE/runs/sweep_paces" "three light-press programs=$CASE/runs/sweep_light"
$PY $CASE/evidence/stick_or_creep.py $CASE/evidence/stick_or_creep.md $CASE/runs/stick $CASE/demo.diff $CASE/base.diff panda@$P two_lines@$T
python3 $CASE/evidence/collect.py $CASE/evidence/probes.md "Coefficients and the pad value alone (scene pace)=$CASE/runs/probe_mu" "Coefficients at three other paces=$CASE/runs/probe_paces" "Lighter presses=$CASE/runs/probe_light" "Press control near 6 N=$CASE/runs/probe_force6"
```
