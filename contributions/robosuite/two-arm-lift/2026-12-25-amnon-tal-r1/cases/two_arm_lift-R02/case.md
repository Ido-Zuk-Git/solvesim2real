# two_arm_lift-R02

## id
two_arm_lift-R02

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
two_arm_lift, variant `sawyer`: two Rethink Sawyer arms facing each other grasp the two handles of a pot and lift it

## kind
wrong modeling

## claim
The simulated Sawyer's shoulder scrapes on its own base, which brakes the base joint (and locks it completely in other scenes), so the hands miss the pot's handles; the real robot has no such contact.

## bug_location
robosuite/models/assets/robots/sawyer/robot.xml:135; robosuite/models/assets/robots/sawyer/robot.xml:146

## bug
The base cylinder and the first link's ball touch with a gap of exactly 0, and the model, unlike Rethink's own collision list, does not exclude the pair, so rounding error switches a large friction brake on joint 0.

## parts
none

## demo_correction
Adds one `<exclude body1="right_arm_base_link" body2="right_l0"/>` at the end of `robosuite/models/assets/robots/sawyer/robot.xml` (after line 263).
Only the bug: the gap of these two shapes is the same at every joint angle, so no true contact is lost; both are still tested against everything else.
It does not touch the model's too large air drag, a separate error that is in both versions (`evidence/drag.md`).
Only a demo: a real fix must settle whether other robots or mounts have such pairs, and whether to exclude the pair or change the shapes.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 2, front camera, 1-11 s: as is a finger of each hand stands on the bar and the hands rise empty (pot 0 mm); corrected the pot is lifted 196 mm
- flips.md | measurement | both | Q8 | flip test, seeds 0-9: 4 failures become successes, 0 lost; harmless change 1 of 20
- cloud.md | measurement | both | Q8 | success per seed under six other +-5 % changes (as is 5-6 of 10, corrected 9 of 10) and with Rethink's Gazebo friction (5 against 6-7 of 10); made by cloud.py, mkdiffs.py, diffs/
- miss.md | measurement | both | Q2,Q8 | hand's miss at the bar, seeds 0-9: as is above 20 mm in exactly the 5 failures; seed 2: 24.1 and 22.6 mm against 12.5 and 14.7 mm; made by miss.py
- torque/table.md | measurement | both | Q1,Q3 | 80 N m on joint 0, no controller, six robosuite scenes: 0.0004 rad/s in five of them, 0.90 mean in this one, 2.24 corrected; made by torque.py, torque_all.sh
- lift_push_as_is.csv | measurement | as-is | Q1,Q3 | robosuite's Lift with its own controller, hand told to move sideways 2 s: joint 0 turns 0.0002 rad
- lift_push_corrected.csv | measurement | corrected | Q1,Q3 | the same with the exclusion: 0.47 rad; made by lift_push.py
- solver.md | measurement | as-is | Q2 | every touching step before 2.4 s: depth -1.67e-16 m, N = T, closed form / logged torque 1.001; made by solver.py
- peak.md | measurement | as-is | Q2 | hardest step (0.960 s): N = T = 2029 N, 162 N m, speed 0.244 to 0.193 rad/s; made by peak.py
- controls.md | measurement | as-is | Q3 | torque test with one change at a time (1 um clearance, no friction, pyramidal cone, 0.5 ms step, tight solver); made by controls.sh
- gap1um.md | measurement | both | Q3 | 1 um clearance instead of the exclusion: bit-identical runs on all 10 seeds
- drag.md | measurement | both | Q1,Q3 | what else brakes joint 0: air drag 79.7 of the 80 N m at 2.24 rad/s (corrected), 0.9 N m at 0.244 rad/s, 4.4 N m at the hardest contact; without air the torque test gives a mean of 1.10 rad/s as is (1.08 predicted); made by drag.py
- noair.md | measurement | both | Q3,Q8 | air density and viscosity 0 in both versions, seeds 0-19: 10 of 20 succeed as is, 20 of 20 corrected, 0 lost; made by cloud.py, diffs/*_noair.diff
- hands.md | measurement | both | Q2,Q8 | how each run of seeds 0-9 ends: failures 0, 2, 9 as is with the pot on the table and empty hands, 1 and 4 as is and 1 corrected with the pot raised 221-223 mm and tilted 48-49 degrees; made by hands.py
- hands_time.md | measurement | both | Q2 | both hands over time, seeds 1, 2, 4 as is and 1 corrected: the pot is tipped by 50 degrees before the fingers close; made by hands_time.py
- series.json | log | both | Q2 | data of the page's plots, seed 2; made by series.py
- layout.json | log | as-is | none | positions drawn in Figure 1; made by layout.py
- page.py | code | none | none | builds explanation.html from the files above

## why_problem
80 N m on joint 0 gives 0.0004 rad/s in Lift, Stack, Door, NutAssembly and TwoArmLift parallel, and a mean of 0.90 rad/s in this scene; expected more than 1.48 rad/s, the planner's fast setting [S7] (`evidence/torque/table.md`). Air drag lowers the 0.90 a little: 1.10 without air (`evidence/drag.md`).
Contact at 0.960 s: 2029 N and 162 N m, twice the 80 N m motor limit, with nothing pressing the parts together (`evidence/peak.md`).
Seed 2: the hands arrive 24.1 and 22.6 mm off centre where 20 mm is the most that clears the bar; corrected 12.5 and 14.7 mm (`evidence/miss.md`).
Success: at the end the pot is more than 100 mm above the table and tilted by less than 30 degrees (`SCENE.md (not included)`).

## why_reality
Base and first link are joined by a rotary joint; Rethink's collision list disables this pair as "Adjacent" [S1].
The joint's limits are 80 N m and 1.74 rad/s [S2]; Rethink's planner moves it at up to 0.88 rad/s by default and 1.48 rad/s in its fast setting [S7].
The two shapes are Rethink's own [S2]; robosuite took them without the list. MuJoCo Menagerie's Sawyer excludes the pair [S8].

## sources
- S1 | https://raw.githubusercontent.com/RethinkRobotics/sawyer_moveit/master/sawyer_moveit_config/srdf/sawyer_base.srdf.xacro | Rethink's collision list, line 92: disable_collisions link1="right_arm_base_link" link2="right_l0" reason="Adjacent" | the pair is never tested
- S2 | https://raw.githubusercontent.com/RethinkRobotics/sawyer_robot/master/sawyer_description/urdf/sawyer_base.urdf.xacro | Rethink's robot description: collision shapes of right_arm_base_link (cylinder, length 0.24, radius 0.08, at z 0.12) and right_l0 (sphere, radius 0.07, at 0.08 0 0.23); joint right_j0 at z 0.08, effort 80, velocity 1.74; Gazebo-only dynamics of right_j0: damping 10, friction 5 | shapes; 80 N m; 1.74 rad/s; 10 N m s/rad and 5 N m
- S3 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/computation/index.rst | MuJoCo documentation, Computation, collision filtering, item 3 (lines 1648-1653): parent and child bodies are not tested unless the parent is the world body; bodies welded together count as one | why this pair is tested
- S4 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/computation/index.rst | the same page, dual problem (label eq:dual), definition of the elliptic cone, and label eq:aref: for friction dimensions of elliptic cones "the reference acceleration reduces to pure damping" | the solver's rule
- S5 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/doc/modeling.rst | MuJoCo documentation, Modeling, solver parameters (line 412): b = 2 / (d_width x timeconst) | 105.3 1/s with 0.95 and 0.02 s
- S6 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/src/engine/engine_core_constraint.c | MuJoCo source, lines 2140-2141: R[1] = R[0]/impratio | friction softness = normal softness / 20
- S7 | https://raw.githubusercontent.com/RethinkRobotics/sawyer_moveit/master/sawyer_moveit_config/config/joint_limits.yaml | Rethink's planning limits of right_j0: medium 0.88 rad/s (active), fast and express 1.48 rad/s (commented alternatives) | 1.48 rad/s
- S8 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/rethink_robotics_sawyer/sawyer.xml | MuJoCo Menagerie's Sawyer model, line 211: exclude body1="base" body2="right_l0" | the pair is excluded
- S9 | https://github.com/ARISE-Initiative/robosuite/issues | robosuite issues and pull requests searched through GitHub's search for: sawyer collision, sawyer contact, sawyer base joint, base_col, link0_collision, exclude contact robot (2026-12-25); titles read | no report of this contact

## strongest_objection
The scene fails easily, and with Rethink's Gazebo joint friction added to both versions the correction saves only 2 of 10 lifts (1 with its damping too), so this contact may matter less in a better arm model.
Answer: none is ever lost, six other +-5 % changes each leave 9 of 10 against 5-6 of 10 (`evidence/cloud.md`), those friction values are simulation settings and not measurements,
and in five other robosuite scenes the joint is locked outright: 0.0004 rad/s at 80 N m (`evidence/torque/table.md`).

## flips
4 of 10 results change (0 success to failure, 4 failure to success); a harmless change flips 1 of 20: flips

## alternatives
- intended or documented behavior | a reason for the contact in robosuite, or a maker's file that wants it | Rethink's list disables the pair [S1], Menagerie excludes it [S8], robosuite's own baxter, spot and gr1 models use exclude lists; no robosuite issue found [S9]; MuJoCo's fixed-parent rule is documented [S3] and leaves the exclusion to the model | refuted
- an artifact of this scene/controller/recording rather than the simulator | a normal base joint without this controller or in other scenes | constant 80 N m, no controller: braked here, locked in five other scenes (evidence/torque/table.md); locked under robosuite's own controller in Lift, 0.0002 against 0.47 rad (evidence/lift_push_*.csv) | refuted
- the real system would do the same | a real joint slower than about 1 rad/s at full torque | Rethink's fast planning setting is 1.48 rad/s (default 0.88) [S7], limit 1.74 rad/s [S2]; simulated mean at full torque 0.90 here, 0.0004 elsewhere | refuted
- the shapes really overlap and the contact is a fair response | a contact that survives a tiny change of size | ball 1 um smaller: bit-identical to the exclusion on seeds 0-9 (evidence/gap1um.md); logged depth is always -1.67e-16 m (evidence/solver.md) | refuted
- the rescues are chance, any small change flips results | as many flips from harmless changes | friction of the pair +-5 %: 1 of 20; six other +-5 % changes: as is 5-6 of 10, corrected 9 of 10 each time, none lost (evidence/cloud.md) | refuted
- another effect of the contact, not its friction | a brake that remains without friction | pair friction 1e-5: still touching, joint reaches 2.24 rad/s as corrected (evidence/controls.md) | refuted
- the model's air drag, not the contact, does the damage | the correction gains nothing once the air is removed | air removed from both versions, seeds 0-19: 10 of 20 as is, 20 of 20 corrected, 0 lost (evidence/noair.md) | refuted
- a numerical setting (time step, solver tolerance, cone) | no brake with other settings | 0.5 ms step, tolerance 1e-15, pyramidal cone: at most 0.0004 rad/s in Lift, below 1.9 rad/s here (evidence/controls.md) | refuted

## reproduce
```bash
# RUN, CLONE, VIDEO, PY: as in SCENE.md (not included), ## commands (bash). PJL_SLOTS=6 PJL_CAP_SIM=2G shortens the flip and cloud tests.
CASE=pjl/cases/two_arm_lift-R02
$RUN --variant sawyer --seed 2 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --variant sawyer --seed 2 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 0 --t1 11 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam front --t0 1 --t1 11 --labels "as is" "corrected"
ffmpeg -y -ss 4 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
# flip test
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/evidence/diffs/pair_up.diff --harmless $CASE/evidence/diffs/pair_down.diff --seeds 0-9 --scene "sawyer=python3 sim/tools/run.py --variant sawyer"
# other small changes (the diffs are in evidence/diffs; mkdiffs.py CLONE OUTDIR remakes them), about 4 min with 6 slots
python3 $CASE/evidence/cloud.py $CASE/runs/cloud $CASE/base.diff $CASE/evidence/diffs 0-9 none arm_up arm_down fric_up fric_down fin_up fin_down real real_up real_down gazebo > $CASE/evidence/cloud.md
# miss at the bar, seeds 0-9 (needs logs)
for s in 0 1 2 3 4 5 6 7 8 9; do $RUN --variant sawyer --seed $s --out $CASE/runs/log/a$s --base $CASE/base.diff; $RUN --variant sawyer --seed $s --out $CASE/runs/log/c$s --base $CASE/base.diff --diff $CASE/demo.diff; done
$PY $CASE/evidence/miss.py $CASE/evidence/miss.md $CASE/runs/log 0-9
# 1 um clearance: compare state_hash and success with runs/log/c<seed> (evidence/gap1um.md)
for s in 0 1 2 3 4 5 6 7 8 9; do $RUN --variant sawyer --seed $s --no-log --out $CASE/runs/gap/$s --base $CASE/base.diff --diff $CASE/evidence/diffs/gap1um.diff; done
# how the failed lifts end
$PY $CASE/evidence/hands.py $CASE/evidence/hands.md $CASE/runs/log 0-9
$PY $CASE/evidence/hands_time.py $CASE/evidence/hands_time.md $CASE/runs/log a1 a4 c1 a2
# without air, seeds 0-19
python3 $CASE/evidence/cloud.py $CASE/runs/noair $CASE/base.diff $CASE/evidence/diffs 0-19 noair > $CASE/evidence/noair.md
# contact values, plot data
$PY $CASE/evidence/solver.py $CASE/evidence/solver.md $CASE/runs/as_is
$PY $CASE/evidence/peak.py $CASE/evidence/peak.md $CASE/runs/as_is
$PY $CASE/evidence/series.py $CASE/evidence/series.json $CASE/runs/as_is $CASE/runs/corrected
$PY $CASE/evidence/layout.py $CASE/evidence/layout.json $CASE/runs/as_is
# base joint alone, no controller; robosuite's own controller in Lift
XA=$(python3 -c "import json;print(json.load(open('$CASE/runs/as_is/run.json'))['export'])"); XC=$(python3 -c "import json;print(json.load(open('$CASE/runs/corrected/run.json'))['export'])")
bash $CASE/evidence/torque_all.sh $CASE/evidence/torque $XA $XC
bash $CASE/evidence/controls.sh $CASE/evidence/controls.md $XA
PYTHONPATH=$XC MUJOCO_GL=disabled pjl/capped.sh $PY $CASE/evidence/drag.py $CASE/evidence/drag.md $CASE/runs/as_is
PYTHONPATH=$XA MUJOCO_GL=disabled pjl/capped.sh $PY $CASE/evidence/lift_push.py $CASE/evidence/lift_push_as_is.csv
PYTHONPATH=$XC MUJOCO_GL=disabled pjl/capped.sh $PY $CASE/evidence/lift_push.py $CASE/evidence/lift_push_corrected.csv
```
