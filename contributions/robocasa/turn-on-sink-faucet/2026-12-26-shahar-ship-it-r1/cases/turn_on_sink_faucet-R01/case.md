# turn_on_sink_faucet-R01

## id
turn_on_sink_faucet-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) with RoboCasa365 1.0.1 (commit 8471065f52d088a0070d310c0d6ed599d099089e) + approved fixes none, MuJoCo 3.3.1

## scene
turn_on_sink_faucet: a Franka Panda follows a published human demonstration and pushes a sink's single-lever faucet open; the water runs above 0.40 rad

## kind
wrong parameter

## claim
The simulated faucet lever is as hard to get moving as a heavy flywheel and rubs several times harder than a real one, so pushes that would open a real faucet fail.

## bug_location
sim/robocasa/robocasa/models/assets/fixtures/sinks/Sink001/model.xml:58; sim/robocasa/robocasa/models/assets/fixtures/sinks/Sink001/model.xml:59

## bug
Both hinges of the faucet lever carry armature 2 kg m2, frictionloss 1 N m and damping 0.5 N m s/rad (the same lines in all 50 sink models); a real lever has less than 0.004 kg m2 and turns with 0.15 to 0.40 N m.

## parts
- P1 | armature="2" adds 2 kg m2 to a lever whose own inertia is 3.0e-5 kg m2 | sim/robocasa/robocasa/models/assets/fixtures/sinks/Sink001/model.xml:58 | kept
- P2 | frictionloss="1" is 2.5 to 5 times the operating torque of real cartridges | sim/robocasa/robocasa/models/assets/fixtures/sinks/Sink001/model.xml:58 | kept
- P3 | damping="0.5" alone exceeds the whole real operating torque above 0.8 rad/s (the real value is unpublished: weakest part) | sim/robocasa/robocasa/models/assets/fixtures/sinks/Sink001/model.xml:58 | kept

## demo_correction
Just before the kitchen is compiled (robosuite/environments/base.py:268, `_initialize_sim`), both lever hinges get armature 0.0005 kg m2, frictionloss 0.3 N m, damping 0.05 N m s/rad, and solimpfriction 0.9999, which keeps the now light lever from sinking under its own weight (0.125 rad without it, 0.0001 rad with it).
Only the bug: no other joint, body, contact or controller value changes; the same code writing the original values gives bit-identical runs.
Only a demo: a real fix belongs in RoboCasa's sink models, must settle the damping by measurement, and should review other fixtures (oven and stove knobs carry armature 1).

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 12 from 12.1 s at half speed: as is the lever creeps to 0.370 rad and no water runs; corrected it opens in 0.39 s (then its last frame is held)
- flips.md | measurement | both | Q8 | flip test on 56 pairs (first and middle third pooled): 8 flips against 4 of 112, p = 0.015
- flips_middle.md | measurement | both | Q8 | the middle third alone, not used before: 2 of 28 against 1 of 56, unclear
- flip_plan.txt | log | none | Q8 | the plan of the extension, written before it ran
- lever.json | measurement | both | Q1,Q2 | seed 12: angle, speed and torques of the lever; largest angle 0.370 rad as is; at most 0.48 N m from the hand when corrected; energy balance within 3 %
- lever.csv | log | both | Q1 | the same as a time series; at 13.80 s hand torque 1.670 = 1.000 friction + 0.113 damping + 0.561 acceleration N m
- coast.json | measurement | both | Q1,Q4 | as is the lever goes on turning for 0.274 s after the last contact; its stored values predict 0.266 s
- geom.json | measurement | as-is | Q1 | contact force 46.3 N at an arm of 36.1 mm at 13.80 s; lever length 93.5 mm
- bench.json | measurement | both | Q3,Q7 | no robot, no contacts, constant hinge torque: 0.45 and 0.9 N m never open the lever as is, 0.45 N m opens the corrected one in 0.14 s, 0.2 N m opens neither
- all_sinks.json | code | none | Q4,Q6 | 50 of 50 sink models carry the same three values on both hinges
- page_numbers.json | measurement | both | Q4 | derived numbers: 533 times the inertia of a heavy real lever, 1530 kg equivalent mass at the hand
- sag.json | measurement | both | Q3 | sinking of the untouched lever: 0.125 rad with soft friction, 0.0001 rad with demo.diff
- dt4.json | measurement | both | Q7 | time step 0.5 ms instead of 2 ms: seeds 0, 12 and 17 end the same way as at 2 ms, on both sides
- variants.md | measurement | both | Q7,Q8 | damping 0.05, 0.2, 0.5 and friction 0.4: seeds 12 and 17 turn to success in every variant (8 seeds of the first third)
- parts.md | measurement | both | Q3 | the inertia alone, or the friction alone, also turns seeds 12 and 17 to success

## why_problem
Lever inertia 2.00003 kg m2 in the compiled model; the lever itself has 3.0e-5 (lever.json), a 0.5 kg, 0.15 m rod 0.00375 (page_numbers.json).
Friction limit 1 N m against 0.20 to 0.40 N m [S1, S2]; from 12.9 to 14.0 s the hand presses with 1.3 to 1.7 N m and the lever still creeps (lever.csv).
After the last contact it coasts 0.274 s (coast.json); a heavy real lever stops within 0.0041 s (page_numbers.json).

## why_reality
A 35 mm single-lever cartridge opens with 0.25 to 0.4 N m and turns with 0.15 to 0.40 N m [S1]; another opens with 0.20 and rotates with 0.25 N m, +0.1/-0.075 [S2].
Armature stands for a motor's rotor behind a gearbox [S3]; a faucet lever has neither.
estimate: lever at most 0.5 kg and 0.15 m, deliberately heavy; the simulated lever's shape in solid steel gives 1.9e-4 to 3.6e-4 kg m2.

## sources
- S1 | https://papasalada.net/images/pdf/en35s.pdf | Sedal data sheet EN-35 S/D (08EN35S0003, version 5, 2024-06-03), page 1, "Operation torque" and opening angle | open-close 0.25 to 0.4 N m, turn 0.15 to 0.40 N m, 23 degrees
- S2 | https://pim.genebre.es/genebre/documents/fichas_tecnicas/100053.pdf | Genebre data sheet 100053 (D35 cartridge), page 3, "Movement torque" | rotation 0.25 N m, open 0.20 N m, each +0.1/-0.075; 25 degrees
- S3 | https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html | MuJoCo 3.3.1 XML reference, body/joint, attribute armature | added inertia "usually due to a rotor ... spinning faster than the joint itself due to a geared transmission"; helps stability "even for small values"
- S4 | https://arxiv.org/html/2603.04356 | RoboCasa365 paper, full text searched | no mention of armature, friction or damping
- S5 | https://arxiv.org/html/2406.02523 | RoboCasa paper, full text searched | no mention of armature, friction or damping
- S6 | https://github.com/robocasa/robocasa/issues | issue and pull-request search on 2026-12-26: armature 0, frictionloss 0, faucet 2, handle joint 5 results, judged by title | none about the lever's values

## strongest_objection
The demonstrations were recorded with this heavy lever and people opened it, so the values are a working choice, and the real damping is unknown.
Answer: a working choice is not a faucet: the friction is 2.5 times the highest datasheet torque [S1] and the inertia 533 times a heavy lever's (page_numbers.json).
The damping does not carry the claim: left at 0.5, seeds 12 and 17 still turn to success (variants.md). One of 56 pairs (seed 0) turns to failure: the light lever is knocked aside.

## flips
8 of 56 results change (1 success to failure, 7 failure to success); a harmless change flips 4 of 112: flips
Pooled over the middle and the first third: the middle third alone, tested first, was "unclear" (2 of 28, 0 success to failure, 2 failure to success; harmless 1 of 56; flips_middle.md) and had no seeds or variants left, so all 28 first-third pairs were added, planned before they ran (flip_plan.txt).
Caution: the first third (6 of 28; harmless 3 of 56) had served to find the bug and, on 8 of its seeds, to choose the correction; p = 0.015 is therefore indicative only. The Scout's own flips used a correction applied after compiling, which left derived values stale; they are not counted here.

## alternatives
- intended or documented behavior | a stated reason for 2 kg m2 or 1 N m | papers [S4, S5], code, docs and issues [S6] give none; MuJoCo documents armature for geared rotors [S3] | refuted
- an artifact of this scene's controller rather than the simulator | the lever behaves normally without the robot | no robot: 0.45 N m never opens it as is, opens it corrected in 0.14 s (bench.json); it coasts 0.274 s with nothing touching it (coast.json) | refuted
- the real system would do the same | real levers need 1 N m or coast | datasheets 0.15 to 0.40 N m [S1, S2]; a heavy lever stops within 0.0041 s (page_numbers.json) | refuted
- the large inertia is needed for numerical stability | the light lever jitters, or results change with the time step | results of seeds 0, 12, 17 are the same at 0.5 ms and 2 ms (dt4.json); energy balance within 3 % (lever.json) | refuted
- the values stand for water pressure or a stiff valve | a real valve has inertia | pressure and seals act as friction, included in the operating torque [S1, S2]; stiffness would stop the lever sooner, not let it coast (coast.json) | refuted
- only the unknown damping matters | no change with damping left at 0.5 | seeds 12 and 17 still turn to success (variants.md), also with inertia or friction alone (parts.md) | refuted

## reproduce
```bash
# in bash, from the workspace root; RUN, VIDEO, PY as in SCENE.md (not included), ## commands
RUN="python3 sim/tools/run.py"; VIDEO="python3 sim/tools/video.py"; PY="$(python3 sim/tools/run.py --python)"
CASE=pjl/cases/turn_on_sink_faucet-R01
$RUN --seed 12 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 12 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 12.1 --t1 13.1 --slow 4 --labels "as is" "corrected"
bash $CASE/evidence/key_clip.sh $CASE/evidence/key.mp4 $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/clip top
"$PY" $CASE/evidence/lever.py $CASE/evidence/lever.json --csv $CASE/evidence/lever.csv $CASE/runs/as_is $CASE/runs/corrected
"$PY" $CASE/evidence/coast.py $CASE/evidence/coast.json $CASE/runs/as_is $CASE/runs/corrected
"$PY" $CASE/evidence/geom.py $CASE/evidence/geom.json $CASE/runs/as_is 13.8
"$PY" $CASE/evidence/bench.py $CASE/evidence/bench.json $CASE/runs/as_is $CASE/runs/corrected
"$PY" $CASE/evidence/all_sinks.py $CASE/evidence/all_sinks.json
"$PY" $CASE/evidence/page_numbers.py $CASE/evidence/page_numbers.json $CASE/evidence/lever.json $CASE/evidence/coast.json $CASE/evidence/geom.json
# sinking of the untouched lever (sag.json also holds seeds 12 and 17)
$RUN --seed 0 --out $CASE/runs/sag_soft --base $CASE/base.diff --diff $CASE/evidence/soft_friction.diff
$RUN --seed 0 --out $CASE/runs/sag_demo --base $CASE/base.diff --diff $CASE/demo.diff
"$PY" $CASE/evidence/sag.py $CASE/evidence/sag.json $CASE/runs/sag_soft $CASE/runs/sag_demo
# time step 0.5 ms (about four times slower)
for s in 0 12 17; do for k in asis fix; do $RUN --seed $s --no-log --out $CASE/runs/dt4/${k}_s$s --base $CASE/base.diff --diff $CASE/evidence/dt4_$k.diff; done; done
D=$CASE/runs/dt4; "$PY" $CASE/evidence/dt4.py $CASE/evidence/dt4.json $D/asis_s0 $D/asis_s12 $D/asis_s17 $D/fix_s0 $D/fix_s12 $D/fix_s17
# other values, and each part alone (pushes.md in the output directory is variants.md, parts.md)
E=$CASE/evidence
python3 pjl/flip.py --out $CASE/runs/settle --base $CASE/base.diff --push d005=$CASE/demo.diff --push d02=$E/variant_d02.diff --push d05=$E/variant_d05.diff --push loss04=$E/variant_loss04.diff --seeds 0,3,6,9,10,12,13,17
python3 pjl/flip.py --out $CASE/runs/parts --base $CASE/base.diff --push armature_only=$E/armature_only.diff --push loss_only=$E/loss_only.diff --seeds 0,3,6,9,10,12,13,17
# flip test: middle.py 0-27 = scene seeds 18-35, spawn 10-19; first.py 0-27 = scene seeds 0-17, spawn 0-9. The first command alone gave "unclear" (flips_middle.md)
H="--base $CASE/base.diff --fix $CASE/demo.diff --harmless $E/harmless_up.diff --harmless $E/harmless_down.diff --seeds 0-27 --all"
eval python3 pjl/flip.py --out $CASE/runs/flips $H --scene '"middle=python3 $E/middle.py"'
eval python3 pjl/flip.py --out $CASE/runs/flips_all $H --scene '"middle=python3 $E/middle.py"' --scene '"first=python3 $E/first.py"'
```
