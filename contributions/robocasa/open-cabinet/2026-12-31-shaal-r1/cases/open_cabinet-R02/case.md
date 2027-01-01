# open_cabinet-R02

## id
open_cabinet-R02

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with robocasa 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes open_cabinet-F01, MuJoCo 3.3.1

## scene
RoboCasa OpenCabinet: a Franka Panda on a mobile base opens the one or two doors of a kitchen cabinet along a published human demonstration; key run variant target, seed 18 (not among the candidate's seeds)

## kind
wrong modeling + wrong parameter

## claim
The simulated Panda finger is a solid wedge, so it can only pinch a cabinet handle and lets go at once; the real finger is bent and hollow behind its tip, closes behind the same handle and stays hooked on it.

## title
Panda gripper fingers collide as solid wedges mounted 6 mm too deep: they pinch a handle that the real bent fingers close behind

## bug_location
robosuite/models/assets/grippers/panda_gripper.xml:32; robosuite/models/assets/grippers/panda_gripper.xml:42; robosuite/models/assets/grippers/panda_gripper.xml:35; robosuite/models/assets/grippers/panda_gripper.xml:45; robosuite/models/assets/grippers/panda_gripper.xml:28; robosuite/models/assets/grippers/panda_gripper.xml:38

## bug
The Panda finger's contact shape is one solid wedge with a 16 x 16 mm flat pad at 33-49 mm, mounted 52.4 mm from the flange, instead of a bent finger with an 18 x 18 mm grooved tip at 36-54 mm, mounted at 58.4 mm.

## parts
- P1 | the finger collides as a solid wedge: the hollow behind the fingertip is filled (27 mm along the finger its inner surface is 0.9 mm from the grip plane instead of 12.7 mm) | robosuite/models/assets/grippers/panda_gripper.xml:32 | kept
- P2 | the pad is a flat 16 x 16 mm box at 33-49 mm along the finger; the real tip is 18 x 18 mm at 36-54 mm with two crossed grooves | robosuite/models/assets/grippers/panda_gripper.xml:35 | kept
- P3 | the fingers are mounted 52.4 mm from the flange instead of 58.4 mm, so the room between palm and pad is 19.4 mm instead of 28.4 mm (added by the Investigator, not in the candidate) | robosuite/models/assets/grippers/panda_gripper.xml:28 | kept

## demo_correction
robosuite/models/assets/grippers/panda_gripper.xml:28-45: each finger becomes nine convex pieces following the real bent finger and its grooved 18 x 18 mm tip; fingers and grip frame (:20) move 6 mm outward.
Only the bug: friction, contact softness, masses, joints and motors are unchanged; the grip frame moves with the fingers so that the recorded motion still aims the fingertips at the same place.
Only a demo: a real fix must settle mesh files or boxes, the list of finger geoms in panda_gripper.py, the computing time, and what the moved grip frame means for recorded demonstrations.

## evidence
- key.mp4 | video | both | Q1,Q2,Q8 | target seed 18, top camera, 5.0-12.4 s, real time: told to open at 7.65 s, the hand leaves and the door stays at 58.5 degrees as is; corrected it stays hooked 3.5 s, drags the door back; after the video it shuts at 13.8 s and the task fails
- run_grip.json | measurement | both | Q1,Q2,Q3 | the two key runs every 0.05 s: at 6.9 s opening 24.3 mm as is, 14.6 mm corrected, bar 23.4 mm wide; 87.5 % of the handle's impulse at the pad's back edge (33-36 mm) as is
- run_contacts.json | measurement | both | Q2,Q4 | key runs: at 6.9 s the bar is 31.9 mm from the fingers' end corrected, 23.8 mm as is; its lean, offset and single contact give 14.6 mm, as logged; at 8.1 s all 588 N are on finger 2, finger 1 presses the door with 514 N
- hand_alone.json | measurement | both | Q1,Q3,Q4,Q7 | the gripper alone closing on fixed bars: at 26 mm depth 24.4 mm as is, 6.9 mm corrected; the finger's surface by rays
- opening_law.json | measurement | both | Q4 | opening predicted from the finger's shape alone against that test: median difference at most 0.58 mm, largest 1.50 mm
- flips.md | measurement | both | Q8 | the flip test on unused seeds
- flipped.md | measurement | both | Q3,Q8 | the 8 flipped unused seeds: in target 18, 23, 29 and pretrain 13 the corrected hand still presses the handle 4.8-10 s after the open command (at most 0.25 s as is); pretrain 10, 11, 18, 19 flip without such a hang
- flips_pooled.md | measurement | both | Q8 | the same test pooled with the Scout's third
- parts.md | measurement | both | Q3,Q7 | eight other versions of the correction on the unused seeds
- franka_boxes.md | measurement | both | Q7 | the maker's own contact boxes instead of our pieces, unused seeds
- first_third.md | measurement | both | Q3 | correction, unmoved grip frame and smooth tip on the Scout's seeds
- first_third_parts.md | measurement | both | Q3 | the correction without one part, mount alone and harmless changes on the Scout's seeds
- judge_flips.md | measurement | both | Q8 | the Judge's own flip test, target 32-47 and pretrain 20-29: 9 of 26, harmless 2 of 52
- judge_parts.md | measurement | both | Q3,Q7 | the Judge's test of the parts, the maker's boxes and a one-hull metal finger on the same seeds
- judge_hull_body.diff | measurement | corrected | Q7 | the Judge's version with the metal finger as one convex hull, real tip and mount
- grip30.md | measurement | both | Q5,Q7,Q8 | the flip test with the real hand's lowest force, 30 N, and finger friction 0.85 (pad) and 0.4
- grip70.md | measurement | both | Q5,Q7 | the same with 70 N
- pr892.md | measurement | both | Q7 | the flip test on top of open pull request 892
- pr893.md | measurement | both | Q7 | the flip test on top of open pull request 893 (finger damping and command delay): unclear
- hand_alone_pr893.json | measurement | both | Q3,Q7 | the gripper alone with pull request 893: at 26 mm depth 24.3 mm as is, 6.3 mm corrected
- run_grip_pr893.json | measurement | both | Q7 | the key seed with pull request 893: both succeed; opening at 6.9 s 24.7 mm as is, 23.5 mm corrected: pinched, not hooked
- pr893_pooled.md | measurement | both | Q7 | the same pooled with the Scout's seeds

## why_problem
Target seed 18, 6.9 s: the closed fingers are 24.3 mm apart, outside a bar 23.4 mm wide (evidence/run_grip.json); expected 0.8 mm behind a straight, centred bar at the corrected run's depth (31.9 mm from the fingers' end), 14.6 mm with the bar leaning 23.4 degrees along the finger and 4.45 mm off centre as in the run (evidence/run_contacts.json).
Gripper alone, bar 26 mm from the fingers' end: closes to 24.4 mm; expected 6.9 mm (evidence/hand_alone.json).
Room between palm and pad: 52.4 + 33.0 - 66.0 = 19.4 mm; expected 58.4 + 36.0 - 66.0 = 28.4 mm [S1], [S2].

## why_reality
The maker's drawing shows a bent finger 54 mm long with an 18 x 18 mm tip on its last 18 mm, grooves 1.95 mm deep [S1]; the maker's own contact model has separate boxes, one named "diagonal finger" [S2].
The fingers' joints are 58.4 mm from the flange [S2], [S3]; the drawing gives about 47 mm from palm to fingertip [S1], the simulator 40.3 mm.
Grasp force 30-70 N [S1]; pad friction estimate: 0.85, rubber on painted or metal handles; finger body friction estimate: 0.4, smooth metal.

## sources
- S1 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | Franka Robotics, Product Manual Franka Hand R50010/1.2/EN: section 5.1, Figure 5.2, section 5.2.4, Figures 5.6 and 5.7 | continuous force 30-70 N; finger 54 mm; tip 18 x 18 mm on the last 18 mm; grooves 1.95 mm, 110 degrees
- S2 | https://raw.githubusercontent.com/frankaemika/franka_ros/develop/franka_description/robots/common/franka_hand.xacro | Franka Robotics, franka_ros, hand description: finger joint origins, finger collision boxes and their comments | mount 0.0584 m; four boxes per finger
- S3 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/hand.xml | MuJoCo Menagerie, Panda hand: finger bodies, fingertip boxes and the contact mesh finger_0 | mount 0.0584 m; the whole metal finger is one contact mesh, which MuJoCo replaces by its convex hull, so this model too fills part of the hollow
- S4 | https://mujoco.readthedocs.io/en/stable/computation/index.html | MuJoCo documentation, Computation, “Convex decomposition”: “the user must decompose it into a union of convex geoms” | a bent part needs several convex geoms
- S5 | https://github.com/ARISE-Initiative/robosuite | history of panda_gripper.xml, documentation, issues and pull requests (searches: panda finger, fingertip, 0.0584, gripper collision mesh, panda_gripper.xml, grip_site panda); diffs of 855, 878, 888, 892, 893 read | no rationale and no report; mesh and mount unchanged since commit 770ee4fd (2020-02-08)

## strongest_objection
The demonstrations were recorded with the wedge fingers and the replayed hand does not react, so a flip shows that the recording no longer fits the real hand, not that the task is impossible; the hooked arm also reaches 3218 N, where a real arm would stop. Only 4 of the 8 unused flips show the long hang; the other 4 part by other contacts (flipped.md). With open pull request 893 applied the key seed succeeds both ways and the flip test is unclear, also pooled.
Answer: the gripper alone, without recording or arm, closes to 24.4 mm instead of 6.9 mm, and a policy trained on these demonstrations learns grips and releases that the real finger does not perform; a stopped arm fails the task as well.
MuJoCo Menagerie's widely used Panda [S3] also fills part of the hollow: its whole metal finger is one convex hull. But the maker's own model [S2] keeps the bend, and with such a hull plus the real tip and mount 6 of 26 results still change in the Judge's test, harmless 2 of 52 (judge_parts.md, judge_flips.md).
Real fingertips can be exchanged [S1], but robosuite draws and names the standard finger, and no wedge-shaped one is documented [S5].

## flips
8 of 26 results change (7 success to failure, 1 failure to success); a harmless change flips 0 of 52: flips
Unused seeds: target 16-31, pretrain 10-19; demo.diff was fixed before this test. Harmless changes: the as-is finger with the pad's size changed by 5 % and mount and grip frame moved by 1 mm (5 % of the 19.4 mm between palm and pad), up and down.
19 of 52 results change (17 success to failure, 2 failure to success); a harmless change flips 2 of 104: flips
The second line is pooled with target 0-15, pretrain 0-9 (the Scout's seeds, on which the correction was settled).
With https://github.com/ARISE-Initiative/robosuite/pull/892 applied, unused seeds: 6 of 26 results change (4 success to failure, 2 failure to success); a harmless change flips 0 of 52: flips
With https://github.com/ARISE-Initiative/robosuite/pull/893 applied, unused seeds: 3 of 26 results change (2 success to failure, 1 failure to success); a harmless change flips 3 of 52: unclear; pooled with the Scout's seeds: 6 of 52 results change (4 success to failure, 2 failure to success); a harmless change flips 5 of 104: unclear
With the real hand's grip [S1] and finger friction (estimate) as the base, unused seeds: 30 N: "5 of 26 results change (4 success to failure, 1 failure to success); a harmless change flips 1 of 52: flips"; 70 N: "7 of 26 results change (6 success to failure, 1 failure to success); a harmless change flips 0 of 52: flips".

## alternatives
- intended or documented behavior | a stated reason for the wedge or for 52.4 mm | none in code, documentation, history, issues or pull requests [S5]; the bent finger is drawn over the wedge; MuJoCo's documentation asks for several convex pieces [S4] | refuted
- an artifact of this scene's controller rather than the simulator | without arm and recording both fingers would close alike | gripper alone: at 26 mm depth 24.4 mm as is, 6.9 mm corrected (hand_alone.json) | refuted
- the real system would do the same | the real finger would have no hollow | the maker's drawing shows the bend [S1]; the maker's contact model has a separate "diagonal finger" box [S2] | refuted
- the flips come from an error of the correction | they would vanish with another model of the real finger | the maker's boxes: 5 of 26; smooth tip: 5 of 26; grip frame not moved: 9 of 26 (franka_boxes.md, parts.md) | refuted
- the flips come from the pad or the mount, not from the hollow | they would remain without the hollow, and pad or mount alone would give them | all thirds (parts.md, first_third.md, first_third_parts.md, judge_parts.md, judge_flips.md): all parts 28 of 78, without mount 25 of 78, without tip 20 of 78, without hollow 7 of 78, mount alone 2 of 78, harmless 4 of 156; last two thirds: hollow alone 8 of 52, tip alone 3 of 52. The hollow (P1) carries the changed results; mount (P3) and tip (P2) alone change no more than a harmless change does. They are real errors of the same finger, corrected together because hollow, tip and mount are dimensions of one drawing; they can also be sent separately | refuted
- the simulated grip is too weak or its friction 2 too high | with a real grip nothing would flip | 30 N: 5 of 26, control 1 of 52; 70 N: 7 of 26, control 0 of 52 (grip30.md, grip70.md); range 30-70 N [S1], friction estimate: 0.85 | refuted
- open pull requests already remove it | the fingers would close alike with them applied | neither touches the shape or mount; with 893 the gripper alone still closes to 24.3 mm as is and 6.3 mm corrected at 26 mm depth (hand_alone_pr893.json). Flips, 892: 6 of 26, control 0 of 52; 893: 3 of 26, control 3 of 52 (unclear), pooled 6 of 52, control 5 of 104 (pr892.md, pr893.md, pr893_pooled.md) | refuted

## reproduce
```bash
# RUN, CLONE, VIDEO, PY: as in SCENE.md (not included), ## commands
# the last line of the flip tables (how many runs were reused) depends on pjl/cache; everything else is the same each time
# the videos end when the shorter run ends (12.45 s), before --t1
# evidence/judge_*.md and judge_hull_body.diff are copies of the Judge's own results, not made here
# evidence/pulls holds the two pull requests' diffs as read on 2026-12-31: they are open and may change
CASE=pjl/cases/open_cabinet-R02
E=$CASE/evidence
V=$E/variants
T1="target=python3 sim/tools/run.py@16-31"; T2="pretrain=python3 sim/tools/run.py --variant pretrain@10-19"
S1="target=python3 sim/tools/run.py@0-15"; S2="pretrain=python3 sim/tools/run.py --variant pretrain@0-9"
$CLONE $CASE/runs/sim
python3 $E/make_diffs.py $CASE/runs/sim $V $E/pulls/pr892.diff $E/pulls/pr893.diff
cmp $V/demo.diff $CASE/demo.diff
$RUN --seed 18 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 18 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $E/angles --t0 5 --t1 14.2 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $E/key.mp4 --cam top --t0 5 --t1 14.2 --labels "as is" "corrected"
ffmpeg -v error -y -ss 5.5 -i $E/key.mp4 -frames:v 1 $E/key_poster.png
$PY $E/run_grip.py $E/run_grip.json $CASE/runs/as_is $CASE/runs/corrected
$PY $E/run_contacts.py $E/run_contacts.json $CASE/runs/as_is $CASE/runs/corrected
$PY $E/hand_alone.py $E/hand_alone.json $CASE/runs/as_is $CASE/runs/corrected
$RUN --seed 18 --out $CASE/runs/pr893_as_is --base $V/base_pr893.diff
$RUN --seed 18 --out $CASE/runs/pr893_corrected --base $V/base_pr893.diff --diff $V/demo_on_pr893.diff
$PY $E/hand_alone.py $E/hand_alone_pr893.json $CASE/runs/pr893_as_is $CASE/runs/pr893_corrected
$PY $E/run_grip.py $E/run_grip_pr893.json $CASE/runs/pr893_as_is $CASE/runs/pr893_corrected
$PY $E/opening_law.py $E/opening_law.json $E/hand_alone.json
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $V/harmless_up5.diff --harmless $V/harmless_dn5.diff --scene "$T1" --scene "$T2" --all
cp $CASE/runs/flips/flips.md $E/flips.md
for s in 18 23 29; do
$RUN --seed $s --out $CASE/runs/flipped/target_${s}_as_is --base $CASE/base.diff
$RUN --seed $s --out $CASE/runs/flipped/target_${s}_corrected --base $CASE/base.diff --diff $CASE/demo.diff
done
for s in 10 11 13 18 19; do
$RUN --seed $s --variant pretrain --out $CASE/runs/flipped/pretrain_${s}_as_is --base $CASE/base.diff
$RUN --seed $s --variant pretrain --out $CASE/runs/flipped/pretrain_${s}_corrected --base $CASE/base.diff --diff $CASE/demo.diff
done
$PY $E/flipped.py $E/flipped.json $E/flipped.md $CASE/runs/flipped target_18 target_23 target_29 pretrain_10 pretrain_11 pretrain_13 pretrain_18 pretrain_19
python3 pjl/flip.py --out $CASE/runs/flips_pooled --base $CASE/base.diff --fix $CASE/demo.diff --harmless $V/harmless_up5.diff --harmless $V/harmless_dn5.diff --scene "target=python3 sim/tools/run.py@0-31" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@0-19" --all
cp $CASE/runs/flips_pooled/flips.md $E/flips_pooled.md
for b in grip30 grip70 pr892 pr893; do
python3 pjl/flip.py --out $CASE/runs/flips_$b --base $V/base_$b.diff --fix $V/demo_on_$b.diff --harmless $V/harmless_up5_on_$b.diff --harmless $V/harmless_dn5_on_$b.diff --scene "$T1" --scene "$T2" --all
cp $CASE/runs/flips_$b/flips.md $E/$b.md
done
python3 pjl/flip.py --out $CASE/runs/flips_pr893_pooled --base $V/base_pr893.diff --fix $V/demo_on_pr893.diff --harmless $V/harmless_up5_on_pr893.diff --harmless $V/harmless_dn5_on_pr893.diff --scene "target=python3 sim/tools/run.py@0-31" --scene "pretrain=python3 sim/tools/run.py --variant pretrain@0-19" --all
cp $CASE/runs/flips_pr893_pooled/flips.md $E/pr893_pooled.md
python3 pjl/flip.py --out $CASE/runs/parts --base $CASE/base.diff --push no_mount=$V/no_mount.diff --push no_hollow=$V/no_hollow.diff --push no_tip=$V/no_tip.diff --push hollow_only=$V/hollow_only.diff --push tip_only=$V/tip_only.diff --push mount_only=$V/mount_only.diff --push flat_tip=$V/flat_tip.diff --push site_fixed=$V/site_fixed.diff --scene "$T1" --scene "$T2"
cp $CASE/runs/parts/pushes.md $E/parts.md
python3 pjl/flip.py --out $CASE/runs/franka --base $CASE/base.diff --push franka_boxes=$V/franka_boxes.diff --scene "$T1" --scene "$T2"
cp $CASE/runs/franka/pushes.md $E/franka_boxes.md
python3 pjl/flip.py --out $CASE/runs/first1 --base $CASE/base.diff --push demo=$V/demo.diff --push site_fixed=$V/site_fixed.diff --push flat_tip=$V/flat_tip.diff --scene "$S1" --scene "$S2"
cp $CASE/runs/first1/pushes.md $E/first_third.md
python3 pjl/flip.py --out $CASE/runs/first2 --base $CASE/base.diff --push no_mount=$V/no_mount.diff --push no_hollow=$V/no_hollow.diff --push no_tip=$V/no_tip.diff --push mount_only=$V/mount_only.diff --push harmless_up5=$V/harmless_up5.diff --push harmless_dn5=$V/harmless_dn5.diff --scene "$S1" --scene "$S2"
cp $CASE/runs/first2/pushes.md $E/first_third_parts.md
$PY $E/build_figures.py $E $E/figures.json
python3 $E/build_page.py $E $E/figures.json $CASE/explanation.html
```
