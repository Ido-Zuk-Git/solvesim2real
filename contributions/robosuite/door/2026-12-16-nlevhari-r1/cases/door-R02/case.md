# door-R02

## id
door-R02

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
Door, seed 0. A Panda turns the spring-loaded handle, swings the panel and holds it open.

## kind
wrong parameter

## claim
The latch has at least 7.60 times the rotational inertia its mass and size allow, and the panel’s assigned mass distribution extends beyond its faces.

## bug_location
robosuite/models/assets/objects/door_lock.xml:22; robosuite/models/assets/objects/door_lock.xml:26; robosuite/models/assets/base.xml:4

## bug
The asset retains two incompatible inertia tensors from a different geometry. MuJoCo uses both for rotational inertia and for the effective shapes exposed to air.

## parts
- P1 | The 0.1 kg rotating latch has spindle inertia 0.0176207 kg·m² against an upper bound of 0.0023176. | robosuite/models/assets/objects/door_lock.xml:26 | kept
- P2 | The panel tensor requires a mass-weighted RMS distance of 30.52 mm from the midplane of a slab only 20 mm thick on each side. | robosuite/models/assets/objects/door_lock.xml:22 | kept
- P3 | The same tensors feed the default fluid model, giving the latch a 2.167 m equivalent box side and changing air torques at both joints. | robosuite/models/assets/base.xml:4 | kept
- P4 | Added during investigation. The fixed frame also has inherited inertial data. | robosuite/models/assets/objects/door_lock.xml:18 | dropped: zero frame degrees of freedom and zero linear and angular speeds throughout (report.json, audit).
- P5 | Added during investigation. The unlocked variant repeats these inertia tags. | robosuite/models/assets/objects/door.xml:22 | dropped: this episode loads only the locked variant (cases/door/run.py, make_env and robosuite/models/objects/xml_objects.py:247–249).

## demo_correction
In robosuite/models/assets/objects/door_lock.xml:22 and :26 the demo uses inertias reproduced by two rectangular blocks inside the panel and three inside the latch.
Only the tensors change. Both masses, centers of mass, surfaces, joints, air settings and input actions stay fixed.
The core sizes are illustrative. A production model needs a justified internal layout and contact testing, particularly at the sharper acceleration spike.

## evidence
- key.mp4 | video | both | Q1,Q2 | Handle return at one tenth speed, 8.50–8.90 s. The largest latch angle gap is 0.06228 rad at 8.710 s (trace.csv).
- handle.png | other | both | Q1,Q2 | Video poster from the maximum angle gap at 8.710 s, measured in trace.csv.
- report.json | measurement | both | Q1,Q2,Q3,Q4,Q5,Q6,Q7 | Compiled shapes, mass matrices, per-body air projections, asset history, input audit, core containment and separation, and the 8.726 s torque balance.
- trace.csv | log | both | Q1,Q2,Q5 | Joint trajectories and spindle inertia terms for all 5,000 outgoing steps. Both succeed, with final hinge angles 0.40265 and 0.40355 rad.
- cores.py | code | corrected | Q2,Q3 | Solves the three positive latch fractions and replaces the overlapping single panel core with two equal blocks of the same combined inertia.
- measure.py | code | both | Q1,Q2,Q3,Q7 | Checks containment and separation for all latch angles, replays four tensor combinations and verifies force moments and direct air couples against joint torques.

## why_problem
report.json, geometry and fixed_baseline_states. The latch exceeds its bound by a factor of 7.603. The panel requires 30.52 mm RMS versus at most 20 mm. Demo values are 0.00025169 kg·m² and 10.50 mm.
At the logged −159.25 rad/s² the spindle term is −2.806 N·m versus at most 0.3691 N·m in magnitude. The pad supplies −1.776 N·m (baseline_peak_balance).
At 5.722 s replacing just the latch tensor changes spindle air torque from −0.049400 to −0.000000734 N·m. At 6.622 s panel air torque on the hinge changes from −0.00007904 to −0.00007006 N·m with just the panel changed.

## why_reality
Any rigid assembly with nonnegative mass inside these surfaces obeys the radius and thickness bounds [S1,S2]. This includes hollow and ballasted parts. The benchmark specifies no particular manufactured unit [S3,S4,S5].
The matching Adroit asset has a 3.53743 kg latch and a panel with 50 mm half-thickness [S3]. The numerical masses and dimensions under test come from the compiled robosuite asset (report.json).
For a prescribed rigid surface motion and identical surrounding flow, internal ballast alone cannot change air traction [S10]. The demo tests the simulator’s sensitivity [S8,S9], without claiming measured drag.

## sources
- S1 | https://ocw.mit.edu/courses/8-09-classical-mechanics-iii-fall-2014/6fe39e8d5ce4ce746ca256dfea665eda_MIT8_09F14_Chapter_2.pdf#page=10 | MIT 8.09, chapter 2, PDF pp. 10–12, equations 2.37–2.40 and 2.45–2.49 | Inertia as a mass integral of squared perpendicular distances, tensor components and parallel-axis shift.
- S2 | https://arxiv.org/pdf/1701.04395#page=4 | Wensing, Kim and Slotine, pp. 4–6, equations 14–18 and bounding volumes | Central second moments from inertia, and the distinction between positive inertia and realizability inside a given shape.
- S3 | https://raw.githubusercontent.com/Farama-Foundation/D4RL/master/d4rl/hand_manipulation_suite/assets/DAPG_door.xml | ADROIT-door v1.5, DOOR block, door and latch inertial, joint and geom elements | Same principal moments, centers and orientations, but 3.53743 kg latch, different shapes and 0.05 m panel half-thickness. Comparison model, not a physical measurement.
- S4 | https://arxiv.org/pdf/1709.10087#page=3 | Rajeswaran et al., p. 3, Fig. 4 caption, referenced by door_lock.xml:3 | Dry friction and closing bias. No geared load specified.
- S5 | https://robosuite.ai/docs/modules/environments.html#door-opening | Door Opening, scene description, goal and start state | A robot turns a handle and opens the randomized door. No specific commercial door or added inertia identified.
- S6 | https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-inertial | body/inertial, joint/armature, option/density and viscosity | Explicit principal moments about the mass center override geometry inference. Reflected inertia has a separate joint parameter. Zero medium parameters disable fluid forces.
- S7 | https://mujoco.readthedocs.io/en/3.9.0/computation/index.html | General framework, equations of motion and notation table, Contact section on the spatial Jacobian | Joint inertia and bias, projected constraint torques, contact acts from first geom towards second.
- S8 | https://mujoco.readthedocs.io/en/3.9.0/computation/fluid.html | Inertia model, equivalent box half-dimensions and drag terms | Default approximation infers dimensions from principal moments. Rotational drag involves fourth powers of transverse sizes.
- S9 | https://raw.githubusercontent.com/google-deepmind/mujoco/3.9.0/src/engine/engine_passive.c | Fluid dispatch and mj_inertiaBoxFluidModel, lines 772–796 and 966–1016 | Full side lengths, local force and torque, and projection at the mass center. Implemented independently in measure.py.
- S10 | https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/what-is-drag/ | NASA Glenn, mechanical interaction, skin friction and form drag | Relative motion, pressure, surface and fluid properties govern drag.
- S11 | https://caee.webhost.utexas.edu/prof/kinnas/FLUIDS/fmnotes/Tables_11e.pdf#page=5 | Table A.3, mechanical properties of air at standard atmospheric pressure, 20 °C row | 1.20 kg/m³ and 1.81 × 10⁻⁵ Pa·s as context for model settings only.
- S12 | https://github.com/ARISE-Initiative/robosuite/issues/384 | Issue body on the door damping helper. GitHub issue search for door and latch separately in title and body | A comment confuses damping with friction. No explanation of the tensors found.
- S13 | https://github.com/ARISE-Initiative/robosuite/pulls?q=is%3Apr+door+in%3Atitle%2Cbody | GitHub pull request search across states for door and separately latch in title and body | No matching inertia correction found. Pinned file history checked independently in report.json.

## strongest_objection
The authors might have tuned resistance or meant to represent a hidden rotor. A reflected load could change joint response, but cannot enlarge the external surface or realize this body tensor [S6,S10].
The two armatures are zero, both original tensors match the differently sized asset [S3], and the latch alone induces +0.03583 N·m of hinge air torque at 6.022 s (report.json).
Only mass support is established. The demo reaches −4,222 rad/s² at 8.620 s, so its impact response and exact trajectory remain unvalidated.

## alternatives
- intended or documented behavior | A deliberately specified auxiliary load or calibrated inertia would explain these values. | The task describes friction and bias [S4,S5]. Both tensors exactly match a different assembly [S3], unchanged since the first file revision (report.json, history). Searches [S12,S13] found no such specification. The engine’s documented approximation [S8] is expected. | refuted
- an artifact of this scene/controller/recording rather than the simulator | The discrepancy would require replay or numerical stepping. | Before control, spindle mass-matrix entry 0.0176207 agrees with the transformed asset. The panel fails its bound directly from the model. Seed 0 matches baseline (report.json). | refuted
- the real system would do the same | Some nonnegative density inside the shapes could supply these moments. | Required RMS spindle radius 419.77 mm versus at most 152.24 mm, panel RMS 30.52 versus 20 mm (report.json, geometry) [S1,S2]. | refuted
- frame, units, duplicate geometry or a hidden transmission | Center shift, another body or reflected inertia would account for the excess. | All visual copies included in the envelope, no latch child, zero armatures, mass-matrix agreement within 10⁻¹² kg·m². The fixed frame never moves (report.json, audit and geometry) [S6]. | refuted
- contact, spring or stop mistaken for inertia | The inferred inertia would rely on equating pad torque with the total dynamic term. | At 8.726 s pad −1.77565, spring −1.12268, limit zero and spindle term −2.80607 N·m are distinct. Balance residual below 10⁻⁶ N·m (report.json, baseline_peak_balance). | refuted
- different motion, medium or other bodies produced the air difference | Changing one tensor at identical positions and velocities would have no effect. | At 6.022 s latch-only replacement changes whole hinge air torque from +0.035827 to +0.000000616 N·m. Air-off passive torques agree within 10⁻¹² N·m (report.json, fixed_baseline_states). | refuted
- other edits or an equally impossible demonstration | Different inputs, mass or geometry, or overlapping or out-of-bounds cores would explain the comparison. | Identical actions, masses, centers and shapes. The single panel block overlapped the base core by 2.3184 mm at reset. Two equal blocks preserve the tensor, clear the spindle cylinder by 7.701 mm throughout and leave at least 0.476 mm inside the panel. All five cores are disjoint. Tensor errors below 10⁻¹⁰ kg·m² (report.json, audit, coverage, separation, demo_cores). | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/door-R02
$RUN --seed 0 --out "$CASE/runs/as_is" --base "$CASE/base.diff"
$RUN --seed 0 --out "$CASE/runs/corrected" --base "$CASE/base.diff" --diff "$CASE/demo.diff"
$VIDEO "$CASE/runs/as_is" "$CASE/runs/corrected" --angles "$CASE/evidence/angles" --t0 5.4 --t1 9.2 --labels "as is" "corrected"
$VIDEO "$CASE/runs/as_is" "$CASE/runs/corrected" --out "$CASE/evidence/key.mp4" --cam handle --t0 8.5 --t1 8.9 --slow 10 --labels "as is" "corrected"
PJL_CAP_MODE=none pjl/capped.sh ffmpeg -loglevel error -y -ss 2.1 -i "$CASE/evidence/key.mp4" -frames:v 1 -threads 1 "$CASE/evidence/handle.png"
MUJOCO_GL=disabled python3 -B sim/tools/execution.py "$PY" "$CASE/evidence/measure.py" "$CASE/runs/as_is" "$CASE/runs/corrected" --out "$CASE/evidence/report.json" --trace "$CASE/evidence/trace.csv"
```
