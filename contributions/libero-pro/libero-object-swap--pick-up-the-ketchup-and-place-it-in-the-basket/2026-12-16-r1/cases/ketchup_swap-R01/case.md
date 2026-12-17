# ketchup_swap-R01

## id
ketchup_swap-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
LIBERO-PRO libero_object_swap: a Franka Panda replays recorded OSC commands to pick the ketchup and place it in the basket.

## kind
wrong parameter + wrong modeling

## claim
The simulated Panda arm is 4–7 times harder to turn at the wrist than the real one (invented motor and hand inertias), so it needs torques the real arm does not need, hits its 12 N·m wrist torque limit, and is braked by air drag a real arm does not feel.

## bug_location
robosuite/models/robots/robot_model.py:78-80; robosuite/models/assets/robots/panda/robot.xml:155-222; robosuite/models/assets/grippers/panda_gripper.xml:16,29,34,39,44; robosuite/models/assets/base.xml:4

## bug
The Panda gets the generic default armature 5/(i+1) kg·m² (2.7–8× Franka's reflected rotor inertia) and made-up link, hand and fingertip inertials (pad: 0.01 kg with 0.01 kg·m², radius of gyration 1 m).

## parts
- P1 | default armature 5.0/(i+1) = 5.0…0.71 kg·m² on every Panda joint (robot.xml sets none); real N²·I_rotor is 0.61…0.21 [S3] | robosuite/models/robots/robot_model.py:78-80 | kept
- P2 | default frictionloss 0.1 N·m and damping 0.1/0.01 N·m·s/rad | robosuite/models/robots/robot_model.py:76-77; robosuite/models/robots/manipulators/panda_robot.py:21 | dropped: not shown wrong; an identified MuJoCo FR3 model uses frictionloss 0.25–1.14 N·m and damping 0.21 [S4], the same order
- P3 | arm link inertials are round numbers (link1 3 kg, I 0.3; link7 0.5 kg, I 0.05) instead of the identified ones [S2] | robosuite/models/assets/robots/panda/robot.xml:155,160,165,173,181,188,209 | kept
- P4 | hand inertials: phantom flange 0.5 kg with I 0.05; hand 0.3 kg with I 0.05–0.09 and COM 0.17 m out; fingers 0.1 kg with I 0.01; pads 0.01 kg with I 0.01 kg·m² | robosuite/models/assets/robots/panda/robot.xml:222; robosuite/models/assets/grippers/panda_gripper.xml:16,29,34,39,44 | kept
- P5 | the air model (density 1.2, viscosity 2e-5, inertia boxes) turns P3/P4 into 0.8–2.45 m drag boxes: 1.60 N·m drag at joint 6 | robosuite/models/assets/base.xml:4 | kept: corrected through P3/P4; base.xml (real air) unchanged

## demo_correction
In robosuite/models/assets/robots/panda/robot.xml (joints 1–7) set armature = Franka motor inertia × gear ratio² (0.6057, 0.6057, 0.4625, 0.4625, 0.2055 ×3) [S3], which takes precedence over the robot_model.py:78-80 default; replace the link1–7 inertials (robot.xml:155-209) and the hand/finger inertials (panda_gripper.xml:16,29,39) by the identified franka_ros values [S2] (hand rotated 90° about z into robosuite's hand frame); make the phantom flange (robot.xml:222) and pad-tip bodies (panda_gripper.xml:34,44) nearly massless (1 g).
Only the bug: geometry, joints, damping, friction, actuators, gains and the air model are untouched (demo.diff: 2 files, inertial and armature attributes only).
Only a demo: a real fix must choose the generic default armature for robots without data (robot_model.py), whether the link side feels all of N²·I_rotor (open), and keep the identified inertials consistent with the visual meshes.

## evidence
- key.mp4 | video | both | Q1,Q2,Q3 | wide camera, t 3.8–8.6 s, lift to release: the same commands move the corrected hand along another path (gripper up to 75 mm apart, measurements.json gripper_path_diff_mm_max)
- fig_torque.png | plot | both | Q1,Q2,Q3 | τ2 and τ6 vs t: as is τ6 on the 12 N·m limit at the first replay action (0.250–0.306 s, 29 steps) and at 4.950–4.976 s near the top of the lift (14); τ2 on 80 N·m at 0.250–0.254 (3), 4.050–4.078 (15), 8.000–8.014 s (8); corrected τ6 never, τ2 4.050–4.058 s (5) (coupling.json); τ6 swings 9.6 vs 2.3 N·m p-p (0.4–1.4 s)
- fig_inertial.png | plot | both | Q1,Q4 | M_ii(q0) split armature/links: wrist (i=5,6,7) 1.51/1.22/0.91 vs 0.23/0.26/0.21 kg·m²
- measurements.json | measurement | both | Q1,Q2,Q3,Q5 | same as-is motion, inertial torque M(q)q̈ max at j6: 13.97 (as-is model) vs 2.90 N·m (identified); air drag max j6 1.599 vs 0.0004 N·m; pad equivalent box 2.449 vs 0.024 m; tracking error median 19.3 vs 19.0 mm; no MuJoCo warnings either way
- seeds.csv | measurement | both | Q2,Q7 | seeds 0–9: 10/10 succeed both; final ketchup shift 12.2–18.5 mm (median 17.5); distance to basket centre 34.6–35.3 vs 26.6–29.2 mm
- analyze.py | code | both | Q3 | script producing measurements.json, fig_torque.png, fig_inertial.png, track.npz
- seeds.py | code | both | Q7 | script producing seeds.csv
- track.npz | log | both | Q3 | grip-site tracking error during the replay, both runs
- coupling.json | measurement | both | Q3,Q5 | OSC as coded (uncouple_pos_ori true), 458 as-is states: coupling C_po max 0.30 m (as-is model) vs 0.22 m (corrected), C_op 4.33 vs 4.47 1/m, differ by up to 0.093 m and 1.20 1/m on the same state; nullspace effect on task acceleration < 1e-13; torque-limit intervals; gripper height (0.41 m at 4.95 s, max 0.43 m at 5.35 s)
- coupling.py | code | both | Q3 | script producing coupling.json

## why_problem
Same motion (as-is log), joint 6 inertial torque 13.97 N·m with the simulated inertia vs 2.90 N·m with the identified one (measurements.json), above the 12 N·m limit; as is, τ6 saturates at the first replay action (29 steps) and at 4.95 s (14), τ2 at 4.05 and 8.0 s (23); corrected τ6 never (fig_torque.png, coupling.json).
Air drag on joint 6 up to 1.599 N·m vs 0.0004 N·m (measurements.json): fingertip pad radius of gyration 1.0 m on a body whose pad lies within 0.026 m (eqs. 11–12).

## why_reality
Franka motor inertia 4.2e-5 / 3.2e-5 kg·m², gear ratio 120 / 80 → N²·I_rotor = 0.61, 0.61, 0.46, 0.46, 0.21, 0.21, 0.21 kg·m² [S3] (simulated 5.0…0.71); identified FR3 armature 0.195 / 0.074 [S4].
Identified hand 0.73 kg with I 0.001–0.0025 kg·m², finger 0.015 kg with I ≤ 2.4e-6 [S2]; joint torque limits 87 (j1–4) and 12 N·m (j5–7) [S1].

## sources
- S1 | https://frankarobotics.github.io/docs/robot_specifications.html | "Limits for Franka Emika Robot (FER)", joint-space limits table | tau_j_max 87,87,87,87,12,12,12 N·m; ddq_max 15,7.5,10,12.5,15,20,20 rad/s²
- S2 | https://raw.githubusercontent.com/frankaemika/franka_ros/develop/franka_description/robots/common/inertial.yaml | all entries (header: identification by Gaz et al.); same values in https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/panda.xml (README step 7) | link1 4.970684 kg … link7 0.735522 kg with full inertias; hand 0.73 kg, I 0.001/0.0025/0.0017; finger 0.015 kg, I 2.375e-6/2.375e-6/7.5e-7
- S3 | https://github.com/frankarobotics/franka_description/blob/main/robots/fer/dynamics.yaml (commit 796e9a00 "add: motor inertia and gear ratios to urdf") | motor_inertia and gear_ratio per joint | 4.206399e-5 kg·m² (j1–2), 3.211626e-5 (j3–7); gear ratio 120 (j1–4), 80 (j5–7); N²·I = 0.6057, 0.4625, 0.2055 kg·m²
- S4 | https://github.com/google-deepmind/mujoco_menagerie/blob/main/franka_fr3/fr3.xml | joint default and joints 5–7; CHANGELOG 2025-04-25 "identified in torque control" | armature 0.195 (j1–4), 0.074 (j5–7); damping 0.21; frictionloss 1.137 (default), 0.763/0.44/0.248 (j5–7)
- S5 | https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-joint-armature | joint/armature definition | "inertia of the spinning body multiplied by the square of the gear ratio"; "improves simulation stability, even for small values"
- S6 | https://mujoco.readthedocs.io/en/stable/computation/fluid.html#inertia-model | inertia model: equivalent inertia box and drag formulas | r_x = sqrt(3/(2M)(I_yy+I_zz−I_xx)); f_D,i = −2ρ r_j r_k |v_i| v_i
- S7 | https://github.com/frankarobotics/libfranka/blob/main/include/franka/robot_state.h | tau_J, tau_J_d field comments | "Measured link-side joint torque sensor signals"; "Desired link-side joint torque sensor signals without gravity"
- S8 | https://github.com/ARISE-Initiative/robosuite/commit/241387d9e20ce2cf81f3f73993b650e1007f7801 | commit "update default gains for robot joints" (2021-02-01), diff of robot_model.py | armature default 0.01 → 5.0/(i+1), no source given
- S9 | https://github.com/ARISE-Initiative/robosuite/issues/239 | maintainer comment | dynamics model "even more simple than … the official Franka repository"; fine because OSC subtracts the dynamics and tasks are quasi-static
- S10 | https://github.com/ARISE-Initiative/robosuite/issues/853 and https://github.com/ARISE-Initiative/robosuite/pull/855 | issue text | Panda fingertip inertia → 2.45 m equivalent box, excessive air drag; open, not merged
- S11 | https://mujoco.readthedocs.io/en/stable/computation/index.html#equation-eq-motion | Computation chapter, "General framework", equation of motion and the table of its terms | M v̇ + c = τ + Jᵀf; c = Coriolis, centrifugal, gravitational; τ = passive (spring-dampers, fluid), actuation, user forces

## strongest_objection
OSC is said to subtract the dynamics [S9], the task still succeeds in 10/10 seeds and the final ketchup moves only 12–18.5 mm.
Answer: with uncouple_pos_ori (this scene) M cancels only in the diagonal blocks of the task acceleration (eq. 10); the coupling C_po, C_op depends on M and differs between the models by up to 0.093 m / 1.20 1/m on the same states (coupling.json), so M changes the motion even below the limits; at the limits the clip cuts (τ6 at the first replay action and 4.95 s, τ2 at 4.05 and 8.0 s), drag 1.60 N·m at j6 is uncompensated, the hand path differs by up to 75 mm; real rotor inertia is 2.7–8× smaller [S3].

## alternatives
- intended or documented behavior | a cited Franka value or a statement that 5/(i+1) models the robot | commit S8 raised 0.01 → 5/(i+1) titled "update default gains", no source; code comment calls it "small"; fingertip drag reported upstream as a defect, open [S10]; S9 justifies it by OSC, but M still enters the task motion through the coupling (eq. 10, coupling.json) and the clip acts at the limits (fig_torque.png) | refuted
- an artifact of this scene/controller/recording rather than the simulator | the inertia gap vanishes when the motion is fixed, or the values come from LIBERO files | same as-is motion, both models: j6 inertial torque 13.97 vs 2.90 N·m (measurements.json); compiled armature 5,2.5,…,0.714 = robot_model.py default, inertials = robosuite robot.xml/panda_gripper.xml (measurements.json armature_asis, equiv_box) | refuted
- the real system would do the same | real reflected rotor inertia ≈ 5/(i+1), hand/pad inertia of order 0.01–0.09 kg·m² | Franka data N²·I_rotor 0.21–0.61 kg·m² [S3]; identified hand/finger inertias 0.001–0.0025 and ≤ 2.4e-6 kg·m² [S2]; a 0.01 kg pad within 0.026 m cannot have k = 1 m (eqs. 11–12) | refuted
- a large armature is needed for numerical stability at dt = 2 ms | corrected run diverges, warns or needs many more solver iterations | corrected: 0 MuJoCo warnings, max 19 solver iterations (as is 25), 10/10 seeds succeed (seeds.csv); MuJoCo: small armature already stabilises [S5] | refuted
- the difference is caused by the recorded commands being tuned on the as-is model | the torque and drag gap would disappear on a motion not tuned to either model | torque and drag were evaluated on the same (as-is) motion with both models; saturation is measured in the as-is run itself | refuted
- already fixed upstream | upstream code without 5/(i+1) or with identified inertials | pinned commit 5ce6643f is the upstream head of the uplift; robot_model.py:78-80 and the inertials are unchanged there; PR #855 (pads only) open [S10] | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/ketchup_swap-R01
$RUN --seed 0 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 0 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam wide --t0 3.8 --t1 8.6 --labels "as is" "corrected"
CAP=3G pjl/capped.sh $PY $CASE/evidence/analyze.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence
for s in 1 2 3 4 5 6 7 8 9; do
  $RUN --seed $s --out $CASE/runs/seeds/as_is_s$s --base $CASE/base.diff --no-log
  $RUN --seed $s --out $CASE/runs/seeds/corrected_s$s --base $CASE/base.diff --diff $CASE/demo.diff --no-log
done
python3 $CASE/evidence/seeds.py $CASE/runs/seeds $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/seeds.csv
CAP=3G pjl/capped.sh $PY $CASE/evidence/coupling.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/coupling.json
```
