# Ruling ketchup_swap-R01

## reran
First launch: `$RUN --seed 0` as is and with `--diff demo.diff` into `runs/judge/{as_is,corrected}` (state hashes bfd0331e…, 499fed47… identical to the Investigator's; scene_metrics identical), seeds 1–9 both ways (`runs/judge/seeds`, seeds.csv identical), `$VIDEO` key.mp4 and angles (rendered without error), `analyze.py` (measurements.json identical). This launch: the revised `evidence/analyze.py` and the new `evidence/coupling.py` on my runs (`runs/judge/evidence2`): measurements.json and coupling.json identical, fig_torque.png byte-identical. demo.diff unchanged since the first review. All numbers in case.md match.

## explanation_check
errors found
returned to the Investigator: yes
- physics, gap | diagram: Figure 3 (the M_ii(q0) bar plot) is illegible at phone width (axis label and legend about 5 px high); Figure 2 and the header line of Figure 6 are at the edge of legibility (about 7–8 px) at 400 px. Right: larger plot and label fonts. Every item of review.md was fixed: eqs. (5)–(10) now state the uncoupled OSC law with the nullspace term as coded (osc.py:454–490, control_utils.py:8–80) and conclude correctly that M cancels only in the diagonal blocks; Figures 4–5 draw every signal and are legible; Figure 7 constructs r_t to scale (checked in the SVG, 8 px per mm); Figure 1 legend and saturation timing, title range 1.9–6.5, S11 for eq. (1), and "20–6700 times" are correct.

## sources_check
- S1 | confirmed: FER joint torque limits 87×4, 12×3 N·m; ddq_max 15, 7.5, 10, 12.5, 15, 20, 20
- S2 | confirmed: franka_ros inertial.yaml values as cited (header: not official, from Gaz et al. identification); same values in Menagerie franka_emika_panda
- S3 | confirmed: motor_inertia 4.206399e-5 (j1–2), 3.211626e-5 (j3–7); gear ratio 120 (j1–4), 80 (j5–7)
- S4 | confirmed: fr3.xml armature 0.195 / 0.074, damping 0.21, frictionloss 1.137 / 0.763 / 0.44 / 0.248; CHANGELOG 2025-04-25 "identified in torque control"
- S5 | confirmed: armature = spinning-body inertia × gear ratio²; improves stability "even for small values"
- S6 | confirmed: equivalent-box half-sizes and quadratic drag formula as cited
- S7 | confirmed: tau_J "Measured link-side joint torque sensor signals"
- S8 | confirmed: commit 241387d9 changes armature default 0.01 → 5.0/(i+1), no source given
- S9 | confirmed: maintainer calls the model simpler than Franka's and fine because OSC subtracts the dynamics; also says the real-robot controller uses Franka's own mass matrix
- S10 | confirmed: issue #853 (2.45 m fingertip box, excessive drag) and PR #855 open, unmerged
- S11 | confirmed: MuJoCo computation chapter, M v̇ + c = τ + Jᵀf, c = Coriolis, centrifugal, gravitational; τ includes passive (spring-dampers, fluid), actuation, user forces

## alternatives_tried
- each kept part matters (armature P1, link inertials P3, hand/finger inertials P4) | ablation of demo.diff into three diffs, seed 0, `runs/judge/ablate_{A,L,H}`, `ablate_an.py` | refuted: each part alone moves the hand 10–70 mm and the final ketchup about 12 mm; armature carries the saturation, P4 the drag
- OSC cancels M so the inertia cannot change the task motion below the limits (maintainer's argument, S9) | `runs/judge/coupling.py` and the case's coupling.py: with uncouple_pos_ori = true, J M⁻¹ Jᵀ blockdiag(Λp, Λo) ≠ I, off-diagonal blocks differ between models by up to 0.093 m / 1.20 m⁻¹ on the same states | refuted
- the 75 mm path difference is chaotic amplification of any tiny model change | as-is with joint frictionloss 0.1 → 0.101 (`runs/judge/perturb_fl.diff`, `perturb_an.py`): gripper path difference max 0.6 mm vs 75.1 mm corrected | refuted
- the values come from the LIBERO scene, not robosuite | compiled armature 5, 2.5, …, 0.714 and inertials equal robosuite robot_model.py:78–80, robot.xml, panda_gripper.xml; OnTheGroundPanda overrides only damping | refuted
- τ2 saturation shows the defect | τ2 hits the simulated 80 N·m, below the real 87 N·m, so only τ6 (12 N·m, real and simulated) is a clean comparison; the ruling rests on τ6, Table 1 and the drag | not used as evidence

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | On one logged motion joint 6 needs 14.0 N·m with the simulated inertia vs 2.9 N·m identified and saturates at the real 12 N·m limit; the fingertip pad has radius of gyration 1 m within a 26 mm body (physically impossible) and adds 1.6 N·m drag |
| Q2 | yes | Corrected values are Franka's reflected rotor inertia [S3] and identified inertials [S2]; τ6 never saturates, drag 0.0004 N·m, 10/10 seeds succeed, no solver warnings |
| Q3 | yes | demo.diff changes only inertial and armature attributes; re-runs reproduce; each kept part changes the outcome in ablation; a 1 % non-bug perturbation moves the hand 0.6 mm vs 75 mm |
| Q4 | yes | Read alone, armature 5/(i+1) on a Franka and a 0.01 kg pad with 0.01 kg·m² predict joints several times too heavy and a 2.45 m drag box |
| Q5 | yes | The same OSC commands move the simulated hand up to 75 mm differently and saturate the wrist; with the uncoupled OSC M enters the task motion even below the limits (eq. 10), and drag is uncompensated, so policies and replays transfer differently to the real arm |
| Q6 | no | The values are robosuite's own generic defaults and placeholder inertials with no source (S8), the fingertip drag is reported upstream as a defect (S10), and the maintainer's justification (S9) is shown not to hold for this controller |
| Q7 | yes | Intended behaviour, scene artifact, real arm, numerical stability, tuned recording, already fixed upstream, OSC cancellation, and chaotic sensitivity are each refuted by a measurement or source |

## overall
bug

## deciding_reason
On the same motion, robosuite's default armature 5/(i+1) and placeholder Panda inertials make the wrist need about five times the torque the identified Franka model needs, driving it to the 12 N·m limit, and the 1 m radius of gyration of the fingertip pads adds air drag no real gripper feels; the identified values remove both, and every kept part matters.

## open_doubts
How much of N²·I_rotor the real link side feels (the torque loop closes on link-side sensors; identified FR3 armature 0.074–0.195 is lower), so the corrected armature is an upper bound; the Corrector must choose. The joint-5 limit of 80 N·m (real 12) is a separate defect not in this case. Corrected joint accelerations exceed Franka's limits in 40 steps (as is 8) because the recorded commands change abruptly. Figure 3 of the explanation is illegible at phone width.
