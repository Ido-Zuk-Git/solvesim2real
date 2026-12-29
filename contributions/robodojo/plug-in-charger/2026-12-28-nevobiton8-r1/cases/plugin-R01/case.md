# plugin-R01

## id
plugin-R01

## simulator
Isaac Lab 2.3.2, the benchmark's fork (commit afca7b09d60d8beb9c1cb28b43066499940b969b) with RoboDojo c178b386181a + approved fixes none, PhysX 107.3.26

## scene
plugin: RoboDojo plug_in_charger, two ARX X5 arms hand over a charger and push it into the middle outlet of a power strip

## kind
wrong parameter

## claim
The simulated ARX X5 arm is 29 times stiffer and 40 times more damped at the shoulder than its maker sets the real arm, so it plugs in a charger that the maker's settings miss.

## title
Benchmark's robot arm is 29 times stiffer than its maker sets the real one, which hides the arm's lag and swing

## bug_location
sim/RoboDojo/env/robot_manager/robot_config/x5.py:42; sim/RoboDojo/env/robot_manager/robot_config/x5.py:43

## bug
The X5 robot description gives all six arm joints stiffness 4400 N m/rad and damping 40 N m s/rad, with no source; ARX's own library sends 150 to 10 and 1 to 0.8.

## parts
- P1 | joint stiffness 4400 N m/rad on all six joints instead of 150, 150, 150, 50, 25, 10 | sim/RoboDojo/env/robot_manager/robot_config/x5.py:42 | kept
- P2 | joint damping 40 N m s/rad on all six joints instead of 1, 1, 1, 0.8, 0.8, 1 | sim/RoboDojo/env/robot_manager/robot_config/x5.py:43 | kept

## demo_correction
Where Isaac Lab sets up a robot's motors (source/isaaclab/isaaclab/assets/articulation/articulation.py:1758), it gives the group "arm" the stiffness and damping of ARX's library instead of the benchmark's.
Only the bug: the two gains; torque and speed limits, armature, gripper, objects and controller are untouched.
Only a demo: the two numbers belong in RoboDojo's x5.py, which a diff of Isaac Lab cannot reach; a real fix must also settle whose gains to ship (ARX's, or those of the benchmark's own arms).

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 2, outlet camera, 5.9-7.3 s, 4x slower: as is the prongs slide into the outlet; corrected they hit the strip 9.3 mm beside it at 6.24 s
- key_poster.png | other | both | Q1 | the frame of key.mp4 at 6.40 s
- flips.md | measurement | both | Q3,Q8 | 10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips
- page_data.json | measurement | both | Q1,Q3 | charger to outlet when the prong tips reach the strip: 0.04 mm as is, 9.26 mm corrected; tracking error of joint 2 in the second before: 0.001 and 0.036 rad
- page_data.py | code | both | Q1 | makes page_data.json from the two logs
- tracking.json | measurement | both | Q3 | tracking error of every joint per phase, from the same logs
- measure.py | code | both | Q3 | makes tracking.json
- arx_gains.txt | measurement | none | Q2 | gains read from ARX's library: 150,150,150,50,25,10 and 1,1,1,0.8,0.8,1
- arx_gains.py | code | none | Q2 | reads them from the file without running it
- arx_gains_v2.txt | measurement | none | Q2 | gains in ARX's newer library V2.1.5: 150,150,150,50,10,10 and 1 for all joints
- arx_gains_v2.py | code | none | Q2 | reads them from the file without running it
- joint_response.txt | measurement | both | Q3,Q4 | joint 2: inertia 0.263 kg m2; an error dies to 37 % in 0.525 s with ARX's gains, in 0.013 s as is
- joint_response.py | code | both | Q3,Q4 | makes joint_response.txt from the arm's URDF and a logged pose
- page_numbers.json | measurement | both | Q4 | the numbers put into the equations of explanation.html
- variants.md | measurement | corrected | Q7 | other gains and friction on seeds 0,1,3, on the benchmark's ramp: failures: ARX 3 of 3, arx5-sdk Cartesian 3 of 3, ARX with friction 3 of 3
- variants_ceiling.md | measurement | corrected | Q7 | 500 and 5 on every joint, the largest pair of the arx5-sdk: 4 of 5 layouts succeed; not the maximum of joints 1-3, whose damping ARX's library limits at 50 (arx_gains.txt)
- variants_sdk_joint.md | measurement | corrected | Q7 | the arx5-sdk's joint-mode gains: 7 of 10 results change, control 0 of 20
- real_speed.txt | measurement | none | Q5,Q7 | joint speeds in recordings of the benchmark's real X5 arms: shoulder up to 2.72, wrist up to 4.07 rad/s
- real_speed.py | code | none | Q5 | makes real_speed.txt
- recorded_motions.txt | measurement | none | Q5,Q7 | calculated lag of joint 2 on the real arms' recorded motions, ramp from the last command: largest 0.039-0.064 rad with ARX's gains, 0.020-0.025 as is; with target speed 0.036-0.060 and less than 0.001 rad
- recorded_motions.py | code | none | Q5,Q7 | makes recorded_motions.txt (a one-joint calculation)
- ramp_judge.md | measurement | both | Q3,Q7 | made by the Judge: ramp from the last command (last) and the same with target speed (lastff), seeds 4,9,12: ARX's gains fail 3 of 3 on each, the shipped gains succeed 3 of 3 on each
- variants/robodojo_last.diff, variants/robodojo_lastff.diff | code | both | Q7 | the Judge's diffs of RoboDojo that change the ramp; a test only, not part of demo.diff
- cartesian_ramp.md | measurement | both | Q7 | ramp from the last command with target speed, seeds 0,1,3: the arx5-sdk's Cartesian gains fail 3 of 3, the shipped gains succeed 3 of 3; the Judge made the run of seed 0 with the Cartesian gains
- run_table.py | code | both | Q7 | makes cartesian_ramp.md from the runs
- demo_joints.npz | log | none | Q5 | joint arrays cut from three real and three simulated recordings of the benchmark

## why_problem
Joint 2 (seed 2): 4400 N m/rad and 40 N m s/rad simulated against 150 and 1 on the real arm [S1]; a swing dies out in 0.013 s instead of 0.525 s (evidence/joint_response.txt).
The plug reaches the strip 0.04 mm from the outlet's middle as is, 9.26 mm with the real gains (evidence/page_data.json); the slot allows 0.23 to 0.50 mm [S7].
All as-is runs succeed; with ARX's gains: 10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips (evidence/flips.md).

## why_reality
ARX's library sends stiffness 150,150,150,50,25,10 and damping 1,1,1,0.8,0.8,1 to the motors [S1]; its V2.1.5 sends 150,150,150,50,10,10 and 1 [S4].
Stanford's arx5-sdk uses 80,70,70,30,30,20 and 2 to 0.7 in joint mode, 200,200,200,120,80,60 and 5 to 1 in Cartesian mode [S2].
The motor's command cannot carry a stiffness above 500 [S2, S3]: 4400 cannot be set on the real arm.

## sources
- S1 | https://github.com/ARXroboticsX/beta (commit 99d786a7645f) | ARX_X5/py/arx_x5_python/bimanual/lib/arx_x5_src/libarx_x5_src.so: constants the controller's constructor stores and statePositionControl sends as k_p, k_d, read from the binary (evidence/arx_gains.py) | 150,150,150,50,25,10 N m/rad (unit for joints 1-3 inferred from the field names and the command's convention); 1,1,1,0.8,0.8,1 N m s/rad; clamps: k_p 500, k_d 50 (joints 1-3) and 5 (joints 4-6); ramps from its own last command and sends a target speed (read from the machine code by the Judge)
- S2 | https://github.com/real-stanford/arx5-sdk (commit 36eabcb618c2) | include/app/config.h, X5 default_kp and default_kd, joint and Cartesian controller; include/hardware/arx_can.h, KP_MAX and KD_MAX | 80,70,70,30,30,20 / 2,2,2,1,1,0.7; 200,200,200,120,80,60 / 5,5,5,1,1,1; 500; 5
- S3 | https://f.foxtech.com/manual/DM-J4310-2EC%20V1.1-V1.0.pdf | Damiao DM-J4310-2EC V1.1 manual (motor of joints 4-6): page 5, block diagram of the MIT mode; parameter range of Kp. Its Kd range is printed as [0, 500], against 0 to 5 in S2, and is not used | torque = Kp x position error + Kd x speed error + added torque; Kp 0 to 500
- S4 | https://github.com/ARXroboticsX/ARX_X5 (commit 17ab709a11) | bimanual/__init__.cpython-312-x86_64-linux-gnu.so (V2.1.5), KP_ARM and KD_ARM of its controller module, read from the binary (evidence/arx_gains_v2.py) | 150,150,150,50,10,10; 1 for all
- S5 | https://github.com/google-deepmind/mujoco_menagerie/tree/main/arx_l5 | arx_l5.xml line 8, joint defaults of a published model derived from ARX's X5A description | frictionloss 0.3 N m
- S6 | https://github.com/RoboDojo-Benchmark/RoboDojo (commit c178b386181a) | env/robot_manager/robot_config/x5.py lines 15-17 and 38-45; src/eval_client/eval_env.py, process_control_info; the repository's issues and pull requests, searched for stiffness, damping, gains, tracking, x5 | 4400; 40; gravity off; no reason or source given; each command is a ramp over 8 physics steps from the measured angle, then 2 steps at the goal
- S7 | https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo (commit 728916015) | geometry of the charger and socket models; data/RoboDojo_real: joint recordings of the real X5 arms (insert_tubes, pack_and_pour_fruit, store_in_safe) | prong 0.80 x 6.26 mm, slot 1.79 x 6.72 mm; speeds up to 2.72 and 4.07 rad/s
- S8 | https://arxiv.org/abs/2607.04434 | RoboDojo's paper, whole text: robot platforms, simulation settings, real-world part | no joint gains given, for the simulated or the real arms; real-world part "not intended to measure direct sim-to-real transfer on matched tasks"; "actuation latency, controller-specific dynamics" among factors "difficult to fully capture in simulation"

## strongest_objection
The case and the videos use the benchmark's ramp, not a real controller's, and with 500 and 5 on every joint (the largest pair of the arx5-sdk) the plug mostly goes in: 4 of 5 layouts succeed. So the arm's hardware does not force the failure; the gains in use do.
Answer: on a ramp from the last command with target speed, ARX's gains and the arx5-sdk's Cartesian gains each fail 3 of 3 while the shipped gains succeed; both controllers use 200 or less at the shoulder, and 4400 is 8.8 times what the motor can be told.
The gains of RoboDojo's own real arms are not published, and its authors' reason for 4400 is not known.

## flips
10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips

## alternatives
- intended or documented behavior | a comment, document, issue or paper gives a reason or a source for 4400 and 40 | read x5.py, the repository, its issues and pull requests, and the paper: none [S6, S8]. The paper names the gap only in general: "not intended to measure direct sim-to-real transfer on matched tasks", with "controller-specific dynamics" and "actuation latency" among factors "difficult to fully capture in simulation" [S8]; that gives neither these gains nor a reason for them. x5.py describes the arm for every X5 task, not this one | refuted
- an artifact of this scene's controller rather than the simulator | on other motions of the arm the gains make no difference | calculated for joint 2 on motions recorded with the real X5 arms, each command a ramp from the last command as in ARX's controller: lag up to 0.039-0.064 rad with ARX's gains, 0.020-0.025 rad as is; with target speed 0.036-0.060 and less than 0.001 rad (evidence/recorded_motions.txt); this scene's largest errors are 0.040 and 0.022 rad. A slower controller was not run | refuted
- the real system would do the same | the gains used on the real arm also plug it in | on the benchmark's ramp ARX's gains fail on 3 of 3 first seeds and 10 of 10 in the flip test; arx5-sdk Cartesian 3 of 3, joint mode 7 of 10 fail (evidence/variants.md, variants_sdk_joint.md). On a ramp from the last command with target speed, arx5-sdk Cartesian also fails 3 of 3 and the shipped gains succeed 3 of 3 (evidence/cartesian_ramp.md). With 500 and 5, the largest pair of the arx5-sdk, 4 of 5 layouts succeed, but neither controller uses it | refuted
- the corrected arm swings too long because the model has no joint friction | with friction the plug goes in | 0.3 N m on every joint [S5]: 3 of 3 still fail (evidence/variants.md) | refuted
- the failure comes from the benchmark's ramp, which restarts from the measured angle at every command, while ARX's library ramps from its own last command | with a ramp from the last command, ARX's gains plug it in | the Judge's runs with that ramp, seeds 4,9,12: ARX's gains fail 3 of 3, the shipped gains succeed 3 of 3 (evidence/ramp_judge.md, last) | refuted
- a real controller also sends the target speed, which removes the lag | with the target speed sent, the plug goes in | the Judge's runs with a ramp from the last command and its slope sent as target speed, seeds 4,9,12: ARX's gains fail 3 of 3, the shipped gains succeed 3 of 3 (evidence/ramp_judge.md, lastff). An earlier test (vendor_ff.diff) sent a wrong speed and is withdrawn | refuted
- this scene fails at any small change | 5 % on the stiffness flips results too | 5 % up and down: 0 of 20 results change (evidence/flips.md) | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/plugin-R01
V=$CASE/evidence/variants
$RUN --seed 2 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 2 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam outlet --t0 5.9 --t1 7.3 --slow 4 --labels "as is" "corrected"
ffmpeg -v error -y -ss 2.0 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$PY $CASE/evidence/page_data.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/page_data.json
$PY $CASE/evidence/measure.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/tracking.json
$PY $CASE/evidence/joint_response.py sim/hf_assets/Assets/Robots/x5/X5A.urdf $CASE/runs/as_is right approach $CASE/evidence/joint_response.txt
$PY $CASE/evidence/page_numbers.py $CASE/evidence/page_data.json $CASE/evidence/joint_response.txt $CASE/evidence/page_numbers.json
mkdir -p $CASE/runs/dl
curl -sfL -o $CASE/runs/dl/arx.so https://raw.githubusercontent.com/ARXroboticsX/beta/99d786a7645f/ARX_X5/py/arx_x5_python/bimanual/lib/arx_x5_src/libarx_x5_src.so
curl -sfL -o $CASE/runs/dl/arx_v2.so https://raw.githubusercontent.com/ARXroboticsX/ARX_X5/17ab709a11/bimanual/__init__.cpython-312-x86_64-linux-gnu.so
python3 -I $CASE/evidence/arx_gains.py $CASE/runs/dl/arx.so $CASE/evidence/arx_gains.txt
python3 -I $CASE/evidence/arx_gains_v2.py $CASE/runs/dl/arx_v2.so $CASE/evidence/arx_gains_v2.txt
# demo_joints.npz was cut from the published HDF5 recordings with: real_speed.py --cut OUT.npz FILE.hdf5 ...
$PY $CASE/evidence/real_speed.py $CASE/evidence/demo_joints.npz $CASE/evidence/real_speed.txt
$PY $CASE/evidence/recorded_motions.py $CASE/evidence/demo_joints.npz $CASE/evidence/joint_response.txt $CASE/evidence/recorded_motions.txt
python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --seeds 2,5,6,10,11,16,19,21,23,27,30,34 --fix $CASE/demo.diff --harmless $V/arm_up5.diff --harmless $V/arm_down5.diff
cp $CASE/runs/flips/flips.md $CASE/evidence/flips.md
python3 pjl/flip.py --out $CASE/runs/variants --base $CASE/base.diff --seeds 0,1,3 --push arx=$CASE/demo.diff --push sdk_cartesian=$V/cart.diff --push arx_friction=$V/vendor_fric.diff
cp $CASE/runs/variants/pushes.md $CASE/evidence/variants.md
python3 pjl/flip.py --out $CASE/runs/ceiling --base $CASE/base.diff --seeds 0,1,3,8,15 --push sdk_maximum=$V/ceil.diff
cp $CASE/runs/ceiling/pushes.md $CASE/evidence/variants_ceiling.md
python3 pjl/flip.py --out $CASE/runs/sdk_joint --base $CASE/base.diff --seeds 0,1,3,7,8,14,15,17,20,26 --fix $V/sdk_joint.diff --harmless $V/arm_up5.diff --harmless $V/arm_down5.diff
cp $CASE/runs/sdk_joint/flips.md $CASE/evidence/variants_sdk_joint.md
# the ramp tests; the Judge made these runs (runs/judge/queue2.sh, first command), evidence/ramp_judge.md is a copy of that table
python3 pjl/flip.py --out $CASE/runs/ramp --base $CASE/base.diff --push arx=$CASE/demo.diff --scene "last=$RUN --companion-diff $V/robodojo_last.diff" --scene "lastff=$RUN --companion-diff $V/robodojo_lastff.diff" --seeds 4,9,12
cp $CASE/runs/ramp/pushes.md $CASE/evidence/ramp_judge.md
# the arx5-sdk's Cartesian gains on the ramp with target speed; the Judge made the run of seed 0 with these gains
for s in 0 1 3; do
  $RUN --seed $s --out $CASE/runs/cart/as_is_s$s --base $CASE/base.diff --companion-diff $V/robodojo_lastff.diff
  $RUN --seed $s --out $CASE/runs/cart/sdk_s$s --base $CASE/base.diff --diff $V/cart.diff --companion-diff $V/robodojo_lastff.diff
done
python3 $CASE/evidence/run_table.py $CASE/evidence/cartesian_ramp.md as_shipped=$CASE/runs/cart/as_is_s0 as_shipped=$CASE/runs/cart/as_is_s1 as_shipped=$CASE/runs/cart/as_is_s3 sdk_cartesian=$CASE/runs/cart/sdk_s0 sdk_cartesian=$CASE/runs/cart/sdk_s1 sdk_cartesian=$CASE/runs/cart/sdk_s3
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected" --t0 2.5 --t1 7.8
```
