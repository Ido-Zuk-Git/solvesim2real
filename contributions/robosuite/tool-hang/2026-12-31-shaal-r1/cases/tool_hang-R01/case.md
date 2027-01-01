# tool_hang-R01

## id
tool_hang-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
tool_hang: a Panda inserts an L-shaped hook frame into a stand, then hangs a wrench on it (robosuite ToolHang)

## kind
wrong parameter + wrong modeling

## claim
The simulated metal rod sinks through the 1 mm wall it should rest on, because it weighs 29 g instead of about 137 g and its contacts are set far too soft; with realistic parts many successful attempts fail.

## title
ToolHang's metal parts are too light and too soft in contact, so the rod sinks through the stand's 1 mm walls

## bug_location
robosuite/environments/manipulation/tool_hang.py:315; robosuite/environments/manipulation/tool_hang.py:316; robosuite/environments/manipulation/tool_hang.py:295; robosuite/environments/manipulation/tool_hang.py:336; robosuite/environments/manipulation/tool_hang.py:337; robosuite/models/objects/composite/hook_frame.py:127; robosuite/models/objects/composite/hook_frame.py:265; robosuite/models/objects/composite_body/ratcheting_wrench.py:132

## bug
The frame's metal has density 500 kg/m3 and all three parts a contact time constant of 0.02 s; MuJoCo scales contact stiffness with mass, which leaves 36 N/mm where steel has about 32000 N/mm.

## parts
- P1 | contact time constant 0.02 s on stand, frame and tool; 0.004 s is the stiffest the 2 ms step allows | robosuite/environments/manipulation/tool_hang.py:295 | kept
- P2 | frame density 500 kg/m3: 0.029 kg instead of 0.137 kg in steel | robosuite/environments/manipulation/tool_hang.py:315 | kept
- P3 | stand density 50000 kg/m3: 8.76 kg | robosuite/environments/manipulation/tool_hang.py:294 | dropped: the real stand's weight, and whether it was held down, are not published; the flips do not need it, and lightening it gave contacts that return energy (up to 1.8 J in first-third seed 36)
- P4 | the wrench's foam grip has the metal's density, so most of its mass is in the foam | robosuite/models/objects/composite_body/ratcheting_wrench.py:132 | kept
- P5 | the rod's tapered tip is a stack of flat slabs; their ledges catch once contacts are stiff (added by the Investigator) | robosuite/models/objects/composite/hook_frame.py:265 | kept

## demo_correction
tool_hang.py:295, 315, 316, 336, 337: metal density 7850 kg/m3 for frame and wrench, contact time constant 0.004 s; hook_frame.py and ratcheting_wrench.py: foam grips 100 kg/m3; hook_frame.py: one smooth solid for the tip's collision shape.
Only the bug: sizes, friction, the stand's weight, the robot and the controller stay as they are.
Only a demo: a real fix must settle the grip's density, keep the benchmark's demonstrations usable, and apply to the other uses of the cone.

## evidence
- key.mp4 | video | both | Q1,Q2,Q5 | seed 17, rim camera, 8.5 to 16 s: as is the rod goes in; corrected its tip stays on the 1 mm rim and the hand loses it
- flips.md | measurement | both | Q8 | unused middle third: 9 of 30 vs 11 of 60 harmless
- flips_pooled.md | measurement | both | Q8 | middle and first third pooled: 22 of 60 vs 23 of 120 harmless
- flips_grip30.md | measurement | both | Q7,Q8 | the same at 30 N grip: 8 of 30 vs 8 of 60 harmless
- flips_grip70.md | measurement | both | Q7,Q8 | the same at 70 N grip: 13 of 30 vs 6 of 60 harmless
- flips_ctl_gain06.md | measurement | both | Q7 | controller gain 0.6: 10 of 30 vs 8 of 60 harmless
- flips_ctl_deep120.md | measurement | both | Q7 | controller inserts to 120 mm: 14 of 30 vs 9 of 60 harmless
- flips_ctl_nowait.md | measurement | both | Q7 | controller without waiting: 7 of 30 vs 8 of 60 harmless, unclear
- check_hollow.md | measurement | both | Q7 | rod of half the density (a tube): 12 of 30 results change
- check_dt.md | measurement | corrected | Q7 | corrected at 1 ms instead of 2 ms: 17 instead of 18 of 30 succeed
- press_test.csv | measurement | both | Q1,Q3 | same start, same push: as is the tip leaves the rim at every push from 2 N, 1.4 to 2.2 mm deep; corrected it stays at 2 and 5 N, only just at 10 N
- press_trace.txt | measurement | corrected | Q1,Q4 | step by step: at 10 N the tip slips off for about 0.02 s, is caught 0.46 mm deep, then rests at 0.0027 mm (predicted 0.0024)
- stiffness_runs.txt | measurement | both | Q3,Q4 | force over depth per contact: 36.1 N/mm as is at rest (seed 36; 41.7 in seed 17, where the tip is moving), 4137 to 4259 N/mm corrected; predicted 36.1 and 4218
- demo_depth.txt | measurement | as-is | Q1,Q7 | 60 published human demonstrations: deepest rod in wall, median 1.54 mm, maximum 5.13 mm
- insertion.csv | log | both | Q1 | seed 17: tip position, lean, depth, forces every 0.05 s
- contact_audit.txt | measurement | both | Q2 | seed 17: depth, contact work and stand slide; no contact deeper than 0.58 mm corrected
- jam_normals.txt | measurement | both | Q7 | what the rod rests on when it stands still: with the slab tip 26.3 of 31.6 N s on slab ledges (seed 31), with the smooth tip none; the large corrected forces in seed 17 come after 15 s, when the hand has lost the frame and levers it
- figure_data.json | measurement | corrected | Q3 | geometry of Figure 1 and the numbers of equations (1) to (7)

## why_problem
As is, 5 N sinks the tip 0.139 mm, more than its 0.10 mm overlap with the wall (figure_data.json, insertion.csv); expected 0.00016 mm.
From the same position a push of 2 N takes it down through the rim as is and not when corrected (press_test.csv).
Human demonstrations: median deepest sinking 1.54 mm in a 1 mm wall (demo_depth.txt).

## why_reality
estimate: 32000 N/mm for a strip of the wall, clamped steel 10 x 10 x 1 mm with 200 GPa [S4].
Steel 7850 kg/m3, rolled brass 8430 to 8730 kg/m3 [S3]; a real 17x19 mm wrench of this type is steel and weighs 187 g [S7].
The real hand grips with 30 to 70 N [S5]; estimate: foam 100 kg/m3, typical of soft foam.

## sources
- S1 | https://mujoco.readthedocs.io/en/stable/modeling.html | Solver parameters, Reference: eq. (2), "the penetration depth at rest", "at least two times larger than the simulation time step" | r = a (1 - d) timeconst^2; 4 ms minimum
- S2 | https://mujoco.readthedocs.io/en/stable/computation/index.html | Soft contact model, Physical realism and soft contacts | contacts are soft by design
- S3 | https://www.engineeringtoolbox.com/metal-alloys-densities-d_50.html | table, rows Steel, Brass - rolled and drawn, Osmium | 7850; 8430 to 8730; 22610 kg/m3
- S4 | https://www.engineeringtoolbox.com/young-modulus-d_417.html | table, rows Steel, Structural ASTM-A36 and Brass | 200 GPa; 102 to 125 GPa
- S5 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | technical data, row "Grasping (continuous) force adjustable [N]" | 30-70 N
- S6 | https://ar5iv.labs.arxiv.org/html/2108.03298 | appendix E.2, Tool Hang (Real) | purchased handbag stand, rods sawn in half, soldering-iron tip on the hook rod; no weights, nothing on fixing the stand
- S7 | https://www.satatools.eu/products/ratcheting-wrenches/double-box-ratcheting-wrenches/st46206st-double-box-ratcheting-wrench-17x19mm | Specifications and Features | 187.00 g, Cr-V steel (same type and size; not confirmed as the same model)

## strongest_objection
On unused seeds at the simulator's 20 N grip the flip test is unclear (9 of 30 vs 11 of 60), nor is it clear at 30 N or with a controller that never waits (7 of 30 vs 8 of 60); the scene flips easily.
Answer: pooled it flips (22 of 60 vs 23 of 120), and on the unused seeds alone it flips at 70 N (13 of 30 vs 6 of 60) and with two of three changed controllers (10 of 30 vs 8 of 60; 14 of 30 vs 9 of 60); every test has the same direction, success to failure.
The rod may be a tube: at half the density 12 of 30 results still change.

## flips
9 of 30 results change (9 success to failure, 0 failure to success); a harmless change flips 11 of 60: unclear
pooled with the first third: 22 of 60 results change (20 success to failure, 2 failure to success); a harmless change flips 23 of 120: flips
grip 30 N: 8 of 30 results change (8 success to failure, 0 failure to success); a harmless change flips 8 of 60: unclear
grip 70 N: 13 of 30 results change (12 success to failure, 1 failure to success); a harmless change flips 6 of 60: flips

## alternatives
- intended or documented behavior | weight and contact softness listed among the simplifications | the docstring of _load_model lists five, neither is among them; MuJoCo documents soft contacts and how to stiffen them [S1]; no upstream issue or pull request on these values | refuted
- an artifact of this scene's controller rather than the simulator | no sinking under human control; no flips with any other controller | human demonstrations sink 1.54 mm (demo_depth.txt); gain 0.6: 10 of 30 vs 8 of 60; 120 mm: 14 of 30 vs 9 of 60; both flip; no waiting for the arm to catch up: 7 of 30 vs 8 of 60, unclear | refuted
- the real system would do the same | a wall that gives about 0.1 mm under 5 N | 0.00016 mm, 886 times stiffer than simulated (figure_data.json, [S4]) | refuted
- the simulated hand is too weak | no flips with a real grip force | 70 N: 13 of 30 vs 6 of 60, flips; 30 N: 8 of 30 vs 8 of 60, unclear | refuted
- the correction itself causes the failures | the rod held by something no real part has | true of the first version (slab ledges, jam_normals.txt), which was discarded before its flip test was read; the smooth tip has no ledges | refuted
- the time step is too coarse for the stiff contacts | other success counts at 1 ms | 17 instead of 18 of 30 succeed (check_dt.md) | refuted
- the result needs the solid-steel weight | no flips with a lighter rod | half the density: 12 of 30 change (check_hollow.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/tool_hang-R01
export PJL_TMP=${PJL_TMP:-$PWD/$CASE/runs/exports}   # the default cache sim/.exports skips files for a new diff
$RUN --seed 17 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 17 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 8 --t1 17 --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam mount --t0 8.5 --t1 16 --slow 1.5 --labels "as is" "corrected"
$PY $CASE/evidence/insertion.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/insertion.csv 4 20
$PY $CASE/evidence/press_test.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/press_test.csv
$PY $CASE/evidence/press_trace.py $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/press_trace.csv > $CASE/evidence/press_trace.txt
$PY $CASE/evidence/figure_data.py $CASE/runs/corrected $CASE/evidence/figure_data.json 12.5
$PY $CASE/evidence/contact_audit.py $CASE/runs/as_is $CASE/runs/corrected > $CASE/evidence/contact_audit.txt
$RUN --seed 31 --out $CASE/runs/slab_31 --base $CASE/base.diff --diff $CASE/evidence/slab_tip_version.diff
$RUN --seed 31 --out $CASE/runs/smooth_31 --base $CASE/base.diff --diff $CASE/demo.diff
$PY $CASE/evidence/jam_normals.py $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/slab_31 $CASE/runs/smooth_31 > $CASE/evidence/jam_normals.txt
$RUN --seed 36 --out $CASE/runs/asis_36 --base $CASE/base.diff
for s in 11 23 3 38; do $RUN --seed $s --out $CASE/runs/main_$s --base $CASE/base.diff --diff $CASE/demo.diff; done
$PY $CASE/evidence/stiffness.py $CASE/runs/as_is $CASE/runs/asis_36 $CASE/runs/main_11 $CASE/runs/main_23 $CASE/runs/main_3 $CASE/runs/main_38 > $CASE/evidence/stiffness_runs.txt
PYTHONPATH=$PJL_TMP/robosuite-5ce6643f3092-pinned-nodiff MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1 $PY -W ignore $CASE/evidence/demo_depth.py 2>/dev/null > $CASE/evidence/demo_depth.txt
bash $CASE/evidence/pooled.sh $CASE/runs/flips_pooled && cp $CASE/runs/flips_pooled/pooled/flips.md $CASE/evidence/flips_pooled.md
bash $CASE/evidence/fliptest.sh $CASE/runs/flips $CASE/base.diff && cp $CASE/runs/flips/pooled/flips.md $CASE/evidence/flips.md
for g in 30 70; do bash $CASE/evidence/fliptest.sh $CASE/runs/flips_grip$g $CASE/evidence/grip$g.diff && cp $CASE/runs/flips_grip$g/pooled/flips.md $CASE/evidence/flips_grip$g.md; done
for v in gain06 deep120 nowait; do python3 $CASE/evidence/make_controller.py $CASE/runs/ctl_$v $v; bash $CASE/evidence/fliptest.sh $CASE/runs/flips_ctl_$v $CASE/base.diff $CASE/runs/ctl_$v && cp $CASE/runs/flips_ctl_$v/pooled/flips.md $CASE/evidence/flips_ctl_$v.md; done
bash $CASE/evidence/checks.sh $CASE/runs/checks && grep -v 'taken from earlier tests' $CASE/runs/checks/hollow/pushes.md > $CASE/evidence/check_hollow.md && grep -v 'taken from earlier tests' $CASE/runs/checks/dt/pushes.md > $CASE/evidence/check_dt.md
```
