# door-R01

## id
door-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
Door — the Panda approaches a latched handle, grips it, turns it and pulls the door open.

## kind
wrong parameter + absent physics

## claim
Before touching the door, the simulated Panda uses more than twice its fifth joint’s specified torque while fighting air drag from oversized fingertip inertias.

## bug_location
robosuite/models/assets/robots/panda/robot.xml:6; robosuite/models/assets/robots/panda/robot.xml:155; robosuite/models/assets/robots/panda/robot.xml:209; robosuite/models/assets/grippers/panda_gripper.xml:16; robosuite/models/assets/grippers/panda_gripper.xml:34; robosuite/robots/fixed_base_robot.py:152

## bug
Body inertias incompatible with their sizes inflate both drag and pose-control demand, while the simulated drive accepts ±80 N·m on joint 5 and omits the Panda torque-command rate constraint.

## parts
- P1 | The physical ranges give joints 1–5 the same ±80 N·m instead of 87 on 1–4 and 12 on 5 [S2]. | robosuite/models/assets/robots/panda/robot.xml:6 | kept
- P2 | The ideal drive clips magnitude alone, admitting gravity-free effort steps too large for direct external torque control [S1, S3, S4]. | robosuite/robots/fixed_base_robot.py:152 | kept
- P3 | Each 0.010 kg pad has three 0.010 kg·m² moments and an off-pad mass center, producing a 2.449 m air cube. | robosuite/models/assets/grippers/panda_gripper.xml:34 | kept
- P4 | Link 7, fixed hand frame, palm and sliding fingers carry excessive body inertia even excluding pads and joint armature. | robosuite/models/assets/robots/panda/robot.xml:209 | kept
- P4a | Separate joint 7 armature of 0.714286 kg·m² affects the controller. | robosuite/models/robots/robot_model.py:79 | dropped: joint armature can include reflected inertia [S11]. No identified rotor value establishes a replacement. It remains unchanged.
- P5 | Added during investigation. Moving links 1–6 violate the same inertia bound by factors of 4.09–6.64 and enter the same controller matrix. | robosuite/models/assets/robots/panda/robot.xml:155 | kept

## demo_correction
Panda robot.xml:6,155 and panda_gripper.xml:16,34 set total motor torque caps from [S2] and fit moving masses to collision meshes and centered pad boxes. The rigid palm carries the combined 0.8 kg.
fixed_base_robot.py:152 limits changes in gravity-free effort to 1.998 N·m per 2 ms step (999 N·m/s), with no separate magnitude cap on that command [S1]. Geometry, total moving mass, armature, air, gains and actions stay fixed.
The demo assumes uniform bodies and an ideal drive. A general fix needs identified masses, alternative hand configurations and validation against the filtered, friction-compensated interface [S4, S6, S7].

## evidence
- key.mp4 | video | both | Q1,Q2 | Handle view, 1.3–5.5 s at two-thirds speed. At 4 s the grip site is 4.5 versus 111.6 mm from the handle center (metrics.json, samples.2000).
- grip.png | other | both | Q1,Q2 | Video poster at 3.5 s. Grip-site distances 5.2 and 111.3 mm (metrics.json, samples.1750).
- metrics.json | measurement | both | Q1,Q2,Q3,Q5,Q7 | All 13 replays. Peak joint 5 motor torque magnitude falls from 26.342 to 12 N·m. At a common state air torque falls from +15.05166 to −0.000074 N·m.
- measure.py | code | both | Q1,Q2,Q3,Q7 | Verifies state hashes, fixed inputs, force reconstruction, geometry bounds, drag, gravity, rates, controller requests, contact timing and final hinge from logged states.
- cap15.diff | code | none | Q3,Q7 | Only joint 5 at 15 N·m. Seed 0 ends at 0.003889 rad.
- cap.diff | code | none | Q3,Q7 | Only joint 5 at 12 N·m. Seed 0 ends at 0.000000590 rad.
- pads.diff | code | none | Q3,Q7 | Only the two tips. Peak motor torque magnitude 15.988 N·m and final hinge 0.005944 rad.
- pair.diff | code | none | Q3,Q7 | Joint 5 at 12 N·m plus tips. Final hinge 0.005911 rad.
- wrist.diff | code | none | Q3,Q7 | Adds link 7, hand and fingers to pair. Frozen joint 5 request changes from −26.288 to −25.077 N·m.
- bodies.diff | code | none | Q3,Q7 | Adds links 1–6 to wrist. Frozen request becomes −17.653 N·m. Final hinge 0.010064 rad.
- rate.diff | code | none | Q3,Q7 | Rate alone retains the opening at 0.402632 rad and permits 24.450 N·m on joint 5.

## why_problem
metrics.json, as_is, samples.500 — at 1.000 s the motor supplies −26.342 N·m, air +15.052 and gravity compensation −1.158. All 540 steps beyond 12 N·m precede first contact at 3.716 s.
From 1.148 to 1.150 s the gravity-free command changes by −14.201 N·m against a strict 2 N·m interval bound [S1, S4]. On seeds 0–2 the demo caps total joint 5 torque at 12 N·m [S2] and limits gravity-free changes to 1.998 N·m per step (metrics.json, peak_abs_U and max_rate, index 4).
The final hinge falls from 0.402647 to 0.014548 rad under identical seed 0 actions, below the 0.3 rad threshold (robosuite/environments/manipulation/door.py:433). This tests replay sensitivity. Real task success remains open.

## why_reality
The Panda description sets 12 N·m on joint 5 [S2]. Torque mode recommends that magnitude and requires a rate below 1000 N·m/s [S1]. Desired effort excludes gravity [S3, S4].
The manufacturer’s rubber tip spans 17.5 × 15.2 × 18.5 mm [S5]. The simulated pad’s own mass and box limit its summed moments to 2.88 × 10⁻⁶ kg·m² (explanation, equation 2).
Reference link 7 axial inertia is an estimated 0.004815 kg·m² [S6, S7]. The proof uses shape bounds independent of material density. Standard air [S8] is close to the model’s air.

## sources
- S1 | https://frankarobotics.github.io/docs/robot_specifications.html | Control Interface Specification, Torque Control Requirements and FER joint-space table, joint torque and derivative rows | 87 N·m on 1–4, 12 on 5–7. Magnitude is recommended in torque mode. Rate strictly below 1000 N·m/s is necessary.
- S2 | https://raw.githubusercontent.com/frankarobotics/franka_ros/develop/franka_description/robots/panda/joint_limits.yaml | Panda joint1–joint7 limit.effort, especially joint5 lines 28–33 | Robot description specifies 87, 87, 87, 87, 12, 12, 12 N·m.
- S3 | https://frankarobotics.github.io/libfranka/latest/structfranka_1_1RobotState.html | RobotState members tau_J and tau_J_d | Desired link-side signal excludes gravity. It differs from the measured torque.
- S4 | https://frankarobotics.github.io/docs/doc/libfranka/docs/overview.html | Realtime commands, Signal Processing, external controller compensation equation and backwards difference for torque rate | 1 kHz, gravity and motor friction compensation, command filtering and rate limiting.
- S5 | https://raw.githubusercontent.com/frankarobotics/franka_ros/develop/franka_description/robots/common/franka_hand.xacro | Left and right finger collision boxes for the rubber tip, lines 51–56 and 90–95 | Tip envelope 17.5 × 15.2 × 18.5 mm in the manufacturer model, not a pad mass measurement.
- S6 | https://raw.githubusercontent.com/frankarobotics/franka_ros/develop/franka_description/robots/common/inertial.yaml | Header disclaimer and link7, hand, leftfinger entries | Reference central moments about local z of 0.004815, 0.0017 and 0.00000075 kg·m². Identification estimates only.
- S7 | https://iris.uniroma1.it/bitstream/11573/1356777/2/Gaz_Postprint_Dynamic-Identification_2019.pdf | Gaz et al., Sections II, III.A equation (1), IV.A and V | Link-side dynamics from interface quantities, separate motor inertia, feasible identification rather than unique material properties.
- S8 | https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/air-properties-definitions/ | NASA Glenn, standard sea-level density and viscosity equations | Reference air 1.229 kg/m³ and 1.73 × 10⁻⁵ Pa·s.
- S9 | https://mujoco.readthedocs.io/en/3.9.0/computation/fluid.html | Fluid forces, Inertia-based model | Equivalent box inferred from mass and principal moments, nonlinear and viscous contributions.
- S10 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/src/engine/engine_passive.c | mj_inertiaBoxFluidModel, lines 965–1021 and passive sum at 914–926 | Full side lengths, local velocities, drag moment divisor 64 and generalized force projection.
- S11 | https://mujoco.readthedocs.io/en/latest/XMLreference.html | compiler inertiafromgeom and inertiagrouprange, joint armature | Geometry group selection and reflected inertia as a separate joint property.
- S12 | https://robosuite.ai/docs/modules/robots.html | Robot properties and Panda row | Torque limits are robot specifications. PandaGripper is the default.
- S13 | https://robosuite.ai/docs/modules/controllers.html | Part controllers and operational space control | Joint torque control, policy versus simulation frequency and inertia scaling.
- S14 | https://github.com/ARISE-Initiative/robosuite/issues/853 | Issue body, Lift reproduction and final joint 5 note | Open report of the pad problem and effort mismatch.
- S15 | https://github.com/ARISE-Initiative/robosuite/pull/855 | Opening description and status | Open proposal to center the pads and set their inertia from size. Leaves joint 5 unchanged. Absent at this pin.

## strongest_objection
The motor includes gravity, and [S1] gives a recommended magnitude in torque mode. The evidence establishes a mismatch to the specified drive and a nontransferable command, without asserting a hard sensor ceiling.
Even removing gravity, joint losses and the entire joint 5 rotor term gives −18.481 N·m at 1 s and −2495 N·m/s starting at 1.148 s (metrics.json, as_is.link5_500 and link_slope5_at574).
Demo peak absolute gravity-free commands on joint 5 are 11.784, 12.204 and 12.268 N·m for seeds 0, 1 and 2 (metrics.json, peak_abs_desired index 4). Seeds 1 and 2 exceed the 12 N·m recommendation [S1]. Joint 6 reaches 14.233 N·m on seed 0.

## alternatives
- intended or documented behavior | Documentation would specify a scaled Panda or the simulated effort groups. | robot.xml:5 calls them physical. Robot specifications [S12] conflict with [S2]. [S9] explains the engine response, while [S14, S15] flag the model inputs, unchanged at the pin. | refuted
- an artifact of this scene/controller/recording rather than the simulator | The commanded spike would disappear in actual torque or the model alone would give normal drag. | Unit gears and gains, zero command-to-force discrepancy and zero forward errors across all logs. Frozen air-on minus air-off gives +15.052 N·m without the controller (metrics.json). | refuted
- the real system would do the same | A feasible mass distribution could produce the moments and the Panda could accept the same direct commands. | The pad exceeds its upper bound by 10,417 times even with concentrated mass. [S1–S5] and the rate test in equation 8 exclude direct transfer. | refuted
- handle impacts or a one-step glitch | Excess requires contact or is isolated. | All 540 excess steps precede touch. Longest uninterrupted interval 0.990 s (metrics.json, as_is). | refuted
- wind, air properties or drag elsewhere | Substituting only pad tensors at fixed pose and speed would leave the load. | Zero wind. Changing only those tensors leaves +0.325 N·m of +15.052. Summed pad viscosity contributes +0.00197 N·m (metrics.json, fixed, [S8–S10]). | refuted
- gravity, transmission losses, rotor inertia or finer command interpolation | Consistent compensation or two 1 ms updates would accommodate the change [S3, S4]. | Gravity removal leaves −7100.29 N·m/s. Even subtracting losses and armature leaves −2495. Two admissible updates sum to less than 2 N·m in magnitude. Passing this necessary endpoint test alone cannot certify either update (metrics.json, as_is). | refuted
- ballast, reflected inertia or deliberate regularization explains the body values physically | The masses fit a combined envelope or only joint inertia is high. | Link 7 through both tips jointly exceed the closed envelope bound by 10.45 times without armature. Removing armature 7 only in the controller changes the request to −31.590 N·m and leaves the fluid inputs untouched (metrics.json). | refuted
- replay drift, retuning or a single seed | Original hashes or command arrays would differ, or other seeds would stay within limits. | All three hashes match and all 13 action streams match their inputs. Seeds 1 and 2 reach 27.124 and 28.761 N·m. Separate seed 0 tests isolate the joint 5 cap, tip changes and rate control. The pair test combines the cap and tips (metrics.json). | refuted
- wider ranges on joints 1–4 drive the change | Restoring ±80 N·m on those four joints alone would change the demo trajectory. | The bodies and full demo runs differ in rate control and ranges on joints 1–4. Restoring those ranges alone reproduced all three demo hashes (runs/judge/probes.sh and audit.txt). The ±87 N·m update follows [S2]. The joint 5 cap alone reduces the seed 0 hinge to 0.000000590 rad (metrics.json, cap). | refuted

## reproduce
```bash
# RUN, VIDEO and PY from SCENE.md (not included)
CASE=pjl/cases/door-R01
$RUN --seed 0 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 0 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 0 --out $CASE/runs/cap15 --base $CASE/base.diff --diff $CASE/evidence/cap15.diff
$RUN --seed 0 --out $CASE/runs/cap --base $CASE/base.diff --diff $CASE/evidence/cap.diff
$RUN --seed 0 --out $CASE/runs/pads --base $CASE/base.diff --diff $CASE/evidence/pads.diff
$RUN --seed 0 --out $CASE/runs/pair --base $CASE/base.diff --diff $CASE/evidence/pair.diff
$RUN --seed 0 --out $CASE/runs/wrist --base $CASE/base.diff --diff $CASE/evidence/wrist.diff
$RUN --seed 0 --out $CASE/runs/bodies --base $CASE/base.diff --diff $CASE/evidence/bodies.diff
$RUN --seed 0 --out $CASE/runs/rate --base $CASE/base.diff --diff $CASE/evidence/rate.diff
$RUN --seed 1 --out $CASE/runs/base1 --base $CASE/base.diff
$RUN --seed 1 --out $CASE/runs/demo1 --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 2 --out $CASE/runs/base2 --base $CASE/base.diff
$RUN --seed 2 --out $CASE/runs/demo2 --base $CASE/base.diff --diff $CASE/demo.diff
# Restore only the ranges on joints 1–4. The combined patch matches runs/judge/keep80.diff byte for byte.
python3 -B -c 'from pathlib import Path as P; import sys; P(sys.argv[3]).write_bytes(P(sys.argv[1]).read_bytes() + P(sys.argv[2]).read_bytes())' $CASE/evidence/bodies.diff $CASE/evidence/rate.diff $CASE/runs/keep80.diff
for seed in 0 1 2; do
  $RUN --seed "$seed" --out "$CASE/runs/keep80_$seed" --base $CASE/base.diff --diff $CASE/runs/keep80.diff --no-log
done
python3 -B -c 'from pathlib import Path; import json,sys; root=Path(sys.argv[1]); state=lambda name: json.loads((root/name/"run.json").read_text())["state_hash"]; matches=[state(f"keep80_{i}")==state(name) for i,name in enumerate(("corrected","demo1","demo2"))]; print(matches); assert all(matches)' $CASE/runs/
MUJOCO_GL=disabled python3 -B sim/tools/execution.py "$PY" $CASE/evidence/measure.py --out $CASE/evidence/metrics.json $CASE/runs/as_is $CASE/runs/corrected $CASE/runs/cap15 $CASE/runs/cap $CASE/runs/pads $CASE/runs/pair $CASE/runs/wrist $CASE/runs/bodies $CASE/runs/rate $CASE/runs/base1 $CASE/runs/demo1 $CASE/runs/base2 $CASE/runs/demo2
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam handle --t0 1.3 --t1 5.5 --slow 1.5 --labels "as is" "corrected"
python3 -B sim/tools/execution.py ffmpeg -loglevel error -y -ss 3.3 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/grip.png
```
