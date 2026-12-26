# nut_assembly_square-R01

## id
nut_assembly_square-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
NutAssemblySquare: a Franka Panda grips a square nut by its handle and drops it around a square peg

## kind
wrong parameter

## claim
The simulated finger pads hold a nut against twisting with up to 2.9 times the torque that friction can give pads of their size at the force with which the simulated hand grips (about 15 N per pad), so a nut that lands crooked on the peg stays rigid in the grip instead of turning.

## bug_location
robosuite/models/assets/objects/square-nut.xml:9; robosuite/models/assets/objects/square-nut.xml:10; robosuite/models/assets/objects/square-nut.xml:11; robosuite/models/assets/objects/square-nut.xml:12; robosuite/models/assets/objects/square-nut.xml:13; robosuite/models/assets/grippers/panda_gripper.xml:35; robosuite/models/assets/grippers/panda_gripper.xml:45

## bug
The torsional friction coefficients (a length, the width of the contact patch) are 0.3 m on the nut and 0.05 m on the 16 mm finger pads, 13 and 2.2 times what sliding friction on the whole pad can give.

## parts
- P1 | torsional friction 0.3 m on all five boxes of the nut; it acts at the pads, the finger bodies and the peg | robosuite/models/assets/objects/square-nut.xml:9 | kept
- P2 | torsional friction 0.05 m on both 16 x 16 mm finger pads; it takes over (larger value wins) once P1 is corrected | robosuite/models/assets/grippers/panda_gripper.xml:35 | kept

## demo_correction
Sets the second friction number to 0.005 m (MuJoCo's default) on the nut's five boxes (square-nut.xml:9-13) and the two finger pads (panda_gripper.xml:35, 45).
Only the bug: sliding and rolling friction, condim, masses and the grip are unchanged.
Only a demo: a real fix must settle the seven other objects with 0.3 m and the other grippers with large values.

## evidence
- key.mp4 | video | both | Q1,Q2,Q3 | seed 4, 5.8-8.0 s, 4x slower: as is the nut stays rigid in the grip and drops around the peg; corrected it turns 67 deg in the grip and ends beside the peg
- flips.md | measurement | both | Q8 | 8 of 40 results change with the correction, 0 of 80 with a harmless +-5 % change
- grip_force.md | measurement | both | Q7,Q8 | grip of 30 N and 70 N per pad: 6 and 2 of 40 results change, 0 of 80 with harmless changes; largest use of the ceiling as is 1.59 and 0.34 in seed 4, 3.63 and 9.92 in seed 7
- page_numbers.md | measurement | both | Q1,Q2,Q3 | seed 4: pad torque / physical limit up to 2.88 as is, 0.99 corrected (5.8-7.2 s); turning in the grip 1.2 and 67.5 deg; seed 7: 5.69 and 0.68
- balance_as_is.json | measurement | as-is | Q1 | every torque on the nut at 6.65 s; they add up to -0.007 N m, the nut's weight
- balance_corrected.json | measurement | corrected | Q2 | the same with the correction
- grip_test.md | measurement | both | Q3,Q7 | no robot, no controller: 15.6 N per pad resists 3.96 N m as is, 0.31 N m corrected; physical limit 0.71 N m
- variants.md | measurement | both | Q3,Q7,Q8 | results for coefficients 0 to 0.1 m, for each part alone, and for 0.3 m kept only at the pads or only at the peg
- twist.py | code | both | Q1 | computes the pads' and the peg's torques from a run's log
- balance.py | code | both | Q1 | torque balance of the nut at one time
- page_numbers.py | code | both | Q1 | reduces the tables of twist.py
- grip_test.py | code | both | Q7 | the bench test
- variants.py | code | both | Q7 | counts the variants' results
- mkdiffs.sh | code | both | Q3,Q8 | writes demo.diff, the harmless and the variant diffs
- variants.sh | code | both | Q7 | runs the variants
- mkgrip.sh | code | both | Q7 | writes the 30 N and 70 N bases (fingers linked)
- grip_force.sh | code | both | Q7 | runs the grip-force test at one force
- grip_force.py | code | both | Q7 | reduces it to grip_force.md
- build_page.py | code | none | Q5 | writes explanation.html and draws its figures from the logs

## why_problem
Seed 4, t = 6.65 s: the pads resist with 0.643 and 0.576 N m; the most that friction 2 on a 16 mm pad can give is 0.341 and 0.285 N m (balance_as_is.json, page_numbers.md).
The ratio reaches 2.88 at 6.69 s and is above 1 for 0.60 s of 5.8-7.2 s; the nut turns at most 1.2 deg in the grip against 67.5 deg corrected (page_numbers.md).

## why_reality
Friction torque of a patch is the sum of distance x friction x pressure [S3], so it is at most friction x normal force x corner distance, 11.3 mm here. The simulated pads press with 12.6-15.1 N, the real hand with 30-70 N [S6]: the ratios below hold at the simulated force, 0.3 m / (2 x 11.3 mm) = 13.3 at any force.
The real rubber tip is 17.5 x 18.5 mm [S2], corner distance 12.7 mm; with it and the highest rubber friction, 4.0 [S5], the peak ratio is still 1.28.
MuJoCo reads the coefficient as the diameter of the contact patch [S1]: 0.3 m is a 300 mm patch.

## sources
- S1 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/computation/index.rst | Contact, condim = 4; also doc/XMLreference.rst, geom friction, and doc/modeling.rst, Contact parameters, same version | torsional coefficients have "units of length which can be interpreted as the diameter of the surface contact patch"; default "1 0.005 0.0001"; element-wise maximum of the two geoms
- S2 | https://raw.githubusercontent.com/frankaemika/franka_ros/develop/franka_description/robots/common/franka_hand.xacro | collision box commented "rubber tip with which to grasp" | 17.5 x 15.2 x 18.5 mm, gripping face 17.5 x 18.5 mm
- S3 | https://roam.me.columbia.edu/sites/default/files/content/papers/haptics07_contact.pdf | Ciocarlie, Lackner, Allen, appendix, eq. (14) | each contact point adds sqrt(x^2+y^2) x mu x pressure to the largest frictional moment
- S4 | https://github.com/ARISE-Initiative/robosuite | git history of square-nut.xml and panda_gripper.xml; docs and issues searched for "torsional" and "friction" | 0.3 since the first release (db4a44ff, 2018-10-26), 0.05 since 770ee4fd (2020-02-08); no rationale found
- S5 | https://www.teachengineering.org/content/nyu_/activities/nyu_heavy/nyu_heavy_activity1_coftable.pdf | table of friction coefficients, row "Solids - Rubber" | static friction 1.0 to 4.0
- S6 | https://download.franka.de/documents/220010_Product%20Manual%20Franka%20Hand_1.0_EN.pdf | section 5, Technical specifications, Mechanical data, p. 12 | "Grasping (continuous) force [N] adjustable: 30-70"; the manual does not say whether this is the force of each finger or of both together

## strongest_objection
The real hand grips with 30-70 N [S6], not 15 N, and could then hold seed 4's nut: at 70 N its pads use only 0.34 of the ceiling, and only 2 of 40 results change (unclear).
Answer: at 30 N 6 of 40 still change (flips), and seed 7 exceeds the ceiling 3.63 times at 30 N and 9.92 times at 70 N (grip_force.md).
Deliberate grasp aid? The pads' 2-4 points already supply up to 0.99 of the limit with 0.005 m, and no source documents 0.3 m as a choice.

## flips
8 of 40 results change (7 success to failure, 1 failure to success); a harmless change flips 0 of 80: flips

## alternatives
- intended or documented behavior | a stated reason for 0.3 m, or MuJoCo advising it | MuJoCo: patch diameter, default 0.005 m [S1]; robosuite docs, code and issues give no reason [S4] | refuted
- an artifact of this scene/controller/recording rather than the simulator | a normal grip without robot and controller | bench test: 3.96 N m at 15.6 N per pad, 5.6 times the physical limit; 0.31 N m corrected (grip_test.md) | refuted
- the real system would do the same | at the simulated grip force: a pad about 46 mm wide or friction 5.8 | real rubber tip 17.5 x 18.5 mm [S2], solids on rubber at most 4.0 [S5]; both together still leave 2.88 x (2/4) x (11.31/12.73) = 1.28 (page_numbers.md) | refuted
- the real hand grips harder and then holds as firmly | no pad above its ceiling and no changed results at 30-70 N [S6] | seed 7 as is reaches 3.63 (30 N) and 9.92 (70 N) times the ceiling, seed 4 1.59 and 0.34; 6 of 40 results change at 30 N (flips), 2 of 40 at 70 N (unclear), harmless 0 of 80 each (grip_force.md) | refuted for the excess torque; at 70 N the effect on results is not established
- the few contact points of a pad need the extra torque | too little resistance without it | corrected run reaches 0.99 of the physical limit (page_numbers.md) | refuted
- the value 0.005 m is arbitrary and decides the results | other small values give other results | 0, 0.002 and 0.005 m: identical results in 40 of 40 episodes; 0.01 m: 8 differ from as is, 7 of them among the 8 of the correction, and 2 differ from the corrected run (variants.md) | refuted
- the episodes change at any disturbance | changes at +-5 % of the coefficients | 0 of 80 (flips.md) | refuted
- only the nut-peg contact matters, not the grip | the same 8 changes when 0.3 m is kept at the pads only, none when it is kept at the peg only | 0.3 m at the pads only: 3 differ from as is, 2 of them among the 8; 0.3 m at the peg only: 8 differ, 6 of them among the 8; the peg contributes, the grip gives most of the changes (variants.md) | refuted
- one of the two parts is enough | the full effect with one part | nut only: 3 results differ from as is; pads only: 0; both: 8 (variants.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands. Run under bash.
CASE=pjl/cases/nut_assembly_square-R01
bash $CASE/evidence/mkdiffs.sh $CASE/runs/diffs       # demo.diff (as demo.diff), the harmless and the variant diffs
$RUN --seed 4 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 4 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 7 --out $CASE/runs/as_is_7 --base $CASE/base.diff
$RUN --seed 7 --out $CASE/runs/corrected_7 --base $CASE/base.diff --diff $CASE/demo.diff
for r in as_is corrected as_is_7 corrected_7; do $PY $CASE/evidence/twist.py $CASE/runs/twist_$r.csv $CASE/runs/$r; done
python3 $CASE/evidence/page_numbers.py $CASE/evidence/page_numbers.md $CASE/runs/twist_as_is.csv $CASE/runs/twist_corrected.csv $CASE/runs/twist_as_is_7.csv $CASE/runs/twist_corrected_7.csv
$PY $CASE/evidence/balance.py $CASE/evidence/balance_as_is.json $CASE/runs/as_is 6.65
$PY $CASE/evidence/balance.py $CASE/evidence/balance_corrected.json $CASE/runs/corrected 6.65
$PY $CASE/evidence/grip_test.py $CASE/evidence/grip_test.md $CASE/runs/as_is $CASE/runs/corrected
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam peg --t0 5.8 --t1 8.0 --slow 4 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 5.5 --t1 8.2 --slow 2 --labels "as is" "corrected"
ffmpeg -y -ss 5.2 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/runs/diffs/harmless_up.diff --harmless $CASE/runs/diffs/harmless_down.diff --seeds 0-19 --scene "scene=python3 sim/tools/run.py" --scene "reset=python3 sim/tools/run.py --placement reset"
cp $CASE/runs/flips/flips.md $CASE/evidence/flips.md
bash $CASE/evidence/variants.sh $CASE/runs/var $CASE/runs/diffs 1      # 400 runs; last argument: runs at once (needs PJL_SLOTS as large)
python3 $CASE/evidence/variants.py $CASE/evidence/variants.md $CASE/runs/flips $CASE/runs/var
bash $CASE/evidence/mkgrip.sh $CASE/runs/diffs        # grip30.diff, grip70.diff: 30 N and 70 N per finger, fingers linked
for f in 30 70; do bash $CASE/evidence/grip_force.sh $CASE/runs/grip $CASE/runs/diffs $f; done      # 320 runs and 8 logged runs
python3 $CASE/evidence/grip_force.py $CASE/evidence/grip_force.md $CASE/runs/flips $CASE/runs/grip $CASE/runs/twist_as_is.csv $CASE/runs/twist_as_is_7.csv
$PY $CASE/evidence/build_page.py $CASE/explanation.html $CASE/evidence $CASE/runs/twist_as_is.csv $CASE/runs/twist_corrected.csv
```
