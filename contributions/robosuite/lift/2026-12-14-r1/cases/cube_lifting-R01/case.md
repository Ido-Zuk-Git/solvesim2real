# cube_lifting-R01

## id
cube_lifting-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, mujoco 3.9.0

## scene
cube_lifting: a Franka Panda picks a 4 cm cube from a table with its parallel gripper, lifts it 10 cm and holds it still for 5 s.

## kind
wrong modeling

## claim
The cube held in the closed, motionless gripper keeps turning at about 3° per second (25° in 8 s); a real grasp that can hold it would not turn at all.

## bug_location
robosuite/models/assets/base.xml:4

## bug
robosuite's global MuJoCo options leave the no-slip friction pass off (noslip_iterations 0), so friction contacts that should stick creep at a steady speed while well inside their friction limit.

## parts
- P1 | global options leave noslip_iterations at 0: soft friction rows creep under a steady load | robosuite/models/assets/base.xml:4 | kept
- P2 | pad and finger contact softness (pad solref "0.01 0.5", finger solref "0.02 1") | robosuite/models/assets/grippers/panda_gripper.xml:35 | dropped: not the cause; pad time constant 0.02 s gives 2.25 °/s and 0.004 s gives 1.93 °/s against 2.84–2.93 °/s as is (probes/toggle_padsolref.json, probes/s1_allsolref.json, probes/s1_stiff.json); the creep stays
- P3 | impratio 20 is the only anti-slip setting | robosuite/models/assets/base.xml:4 | dropped: not a separate bug; impratio scales the creep (100: 0.62 °/s, 1000: 0.074 °/s; 1: 13.8° slip in 0.5 s) but no value removes it, as MuJoCo documents [S2]; it is part of the mechanism of P1

## demo_correction
Adds noslip_iterations="10" to the global <option> line in robosuite/models/assets/base.xml:4, so MuJoCo re-solves the friction rows as hard constraints after each step.
Only the bug: one attribute is added and nothing else changes in the model; the no-slip pass also acts on joint and tendon frictionloss rows (here the finger slides, frictionloss 1 N), which was tested as an alternative (no effect on the result).
Only a demo: a real fix must settle global versus per-gripper scope, iteration count, run-time cost, stability on every robot and gripper, and the frictionloss and equality side effects (lessons.md (not included), cube_lifting-F01).

## evidence
- key.mp4 | video | both | Q1,Q2 | top camera, t 5.0–13.85 s, real speed: as is the cube turns ~25° between the pads; corrected it does not move
- toggle_on.json | measurement | both | Q1,Q3 | from one identical state at t = 10.0 s (seed 1): noslip off → 10 stops the turn: ω −2.84 → 0.000 °/s; Δψ 10.0–13.85 s −11.03° vs −0.02°; finger1 −2.23 vs −0.01 mm
- toggle_off.json | measurement | both | Q1,Q3 | from one identical corrected state at t = 10.0 s: noslip 10 → 0 starts the turn: ω −0.008 → −3.23 °/s; Δψ −0.03° vs −12.64°; finger1 −4.02 mm
- plots/fig_toggle.svg | plot | both | Q3 | ψ(t) of the four toggle branches (Figure 6 of the explanation)
- plots/fig_psi.svg | plot | both | Q1,Q2 | ψ(t), as is 27.3° (5.7 s) → 2.9° (13.8 s); corrected 28.9° → 28.8°
- forces_as_is.json | measurement | as-is | Q2,Q4 | per-finger N, T, s, h every 0.05 s; at 11.0 s N 17.63 N, T 10.30 N, s 11.68/12.49 mm, h 20.66 mm; pad slip 1.19 mm/s at pad friction ratio 0.27; t ≥ 5.7 s required (s1+s2)/(2h) ≤ 0.951, min μ̄_k 1.794 (review_checks.json)
- forces_corrected.json | measurement | corrected | Q2,Q4 | same with noslip: pad slip 0.02 mm/s, pad friction ratio 0.50, (s1+s2)/(2h) ≤ 0.993 < μ̄_k ≥ 1.765 (review_checks.json)
- probes/toggle_impratio100.json | measurement | as-is | Q3,Q5 | same-state impratio 20 → 100: ω 2.84 → 0.62 °/s (factor 4.6; 1/impratio predicts 5)
- probes/toggle_impratio1.json | measurement | as-is | Q5 | same-state impratio 20 → 1: cube slips 13.76° in about 0.5 s, then is aligned and stops
- probes/toggle_padsolref.json | measurement | as-is | Q5 | same-state pad solref 0.02 1: ω 2.25 °/s (P2 dropped)
- probes/s1_fl0_noslip10.json | measurement | corrected | Q5 | finger frictionloss 0 with noslip: hold Δψ 0.04°; without noslip (s1_fl0.json) 14.64°
- probes/s0_base.json | measurement | as-is | Q6 | seed 0 also turns 3.28° in the hold; with noslip (s0_noslip10.json) −0.12°
- probes/s34_base.json | measurement | as-is | Q6 | seed 34 turns 0.10° in the hold (0.005° with noslip, s34_noslip10.json)
- probes/s1_imp1000.json | measurement | as-is | Q5 | whole episode impratio 1000: hold rate 0.074 °/s, still nonzero
- review_checks.json | measurement | both | Q2,Q4 | force balance N1 = N2, T1 = T2 (within 2.5 %, t ≥ 5.7 s); T/N 0.5844 = (s1+s2)/(2h) 0.5848 at 11.0 s; hold pad ratio 0.19–0.34; finger slide 1.05 mm/s (5.7–8.85 s), 0.64 mm/s (hold); solver at 11.0 s: Newton, elliptic, noslip 0, R_n 0.809, R 0.0404 (R_n/R = 20.00), Â 0.686

## why_problem
As is, seed 1, hand still (≤ 0.11 °/s, runs/as_is log): cube turns at −2.84…−3.12 °/s for 8 s, ψ 27.3° → 2.9° (forces_as_is.json, toggle_on.json).
The grasp can hold it by Coulomb's law: force and moment balance require T/N = (s1+s2)/(2h) ≤ 0.951 < available μ̄_k ≥ 1.794 (review_checks.json); the pad slides at 1.19 mm/s while using 0.19–0.34 of its friction limit, which sliding friction forbids.
With noslip on: −0.008 °/s, pad slip 0.02 mm/s, cube still lifted to 99.80 mm (runs/corrected/run.json).

## why_reality
A dry contact either sticks (friction below μN) or slides at μN; a squeezed block that cannot be held snaps round until wedged [S10], in milliseconds, it does not turn steadily.
Real grasp force is larger than in the model: Franka Hand 30–70 N continuous [S8], simulated 17.6 N per finger; dry rubber or plastic on wood μ 0.4–0.95 [S9].
MuJoCo calls slow slip expected behaviour of its soft model [S1, S3, S6]; it recommends Newton, elliptic cones and a large impratio to reduce it, and NoSlip where stronger suppression is required ("the simulation may become less robust") [S1]. robosuite follows the recommended route (Newton, elliptic, impratio 20; review_checks.json) but documents no choice about the 2.84 °/s that remains [S7].

## sources
- S1 | https://mujoco.readthedocs.io/en/stable/overview.html#soft | Overview, "Softness and slip": "gradual contact slip cannot be avoided … not because the solver is unable to prevent slip … but because it is not trying to prevent slip"; "using the Newton solver with elliptic friction cones and large value of impratio is the recommended way of reducing slip"; NoSlip "for situations where stronger slip suppression is required", "the simulation may become less robust" | qualitative
- S2 | https://mujoco.readthedocs.io/en/stable/XMLreference.html | option/noslip_iterations: "The default setting 0 disables this post-processing step"; option/impratio (default 1): "reducing slow slippage without … guaranteeing exact sticking" | noslip default 0
- S3 | https://mujoco.readthedocs.io/en/stable/modeling.html#csolver | "Solver parameters" eq. (1) "a1 + d·(b v + k r) = (1 − d)·a0", eq. (2) b = 2/(d_w·timeconst); "Slow slippage": "a persistent tangential load can produce a nonzero steady slip velocity. This is expected behavior" | eqs. (6), (7)
- S4 | https://mujoco.readthedocs.io/en/stable/computation/index.html | "Constraint solver": eq. (12) R = (1 − d)/d · Â; friction rows: reference acceleration pure damping; "NoSlip post-processing pass": "re-solves the friction dimensions only … with R = 0 … suppresses the contact slip that is inherent to soft-constraint models" | eqs. (7), (9)
- S5 | https://github.com/google-deepmind/mujoco/blob/3.3.0/src/engine/engine_core_constraint.c | "set R[1] = R[0]/impratio" (same rule on main) | eq. (8)
- S6 | https://github.com/google-deepmind/mujoco/issues/3328 | pinched object creeps inside the friction cone, ∝ 1/impratio, noslip 10 reduces it ~110×; maintainer: "This is WAI" | qualitative
- S7 | https://github.com/ARISE-Initiative/robosuite | search of issues, PRs and docs: no mention of noslip; impratio="20" in base.xml since "robosuite initial release" (also `git log -S impratio` in sim/robosuite: db4a44ff) | no documented rationale
- S8 | https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf | Product Manual Franka Hand R50010 v1.2, §5.1 "Mechanical Data": "Grasping (continuous) force adjustable [N] 30-70"; no fingertip material given | 30–70 N
- S9 | https://web.mae.ufl.edu/designlab/Class%20Projects/Background%20Information/Friction%20coefficients.htm | "Static Friction Coefficient": soft rubber on dry wood 0.95, hard rubber 0.7, soft plastic 0.7, hard plastic 0.4 | 0.4–0.95
- S10 | https://goldberg.berkeley.edu/Orienting-Polygonal-Parts-without-Sensors-Algorithmica-1993.pdf | Goldberg 1993, §3: "During a squeeze, the part rotates so as to reduce the diameter"; "Friction between the part and the jaws can produce wedged configurations" | qualitative

## strongest_objection
MuJoCo calls slow slippage "expected behavior" of its regularised model and recommends a large impratio over noslip, which "may become less robust" [S1, S3]; robosuite's impratio 20 could be a deliberate trade.
Answer: robosuite documents no such trade [S7], and at impratio 20 the effect is 25° in 8 s on a held object (−2.84 °/s); noslip removes it from the same state (0.000 °/s), and the single seed-1 run was not slower (19.6 s vs 21.9 s wall). Cost and robustness remain for the Corrector.

## alternatives
- intended or documented behavior | robosuite documenting that held objects may creep, or choosing noslip off on purpose | MuJoCo: slow slip is expected in its soft model [S1, S3, S6]; Newton + elliptic + large impratio is the recommended reduction, NoSlip the documented means of stronger suppression, possibly less robust [S1]; robosuite follows the recommended route (Newton, elliptic, impratio 20; review_checks.json) but documents no choice about the 2.84 °/s that remains, has no noslip anywhere and no rationale for its options [S7] | refuted
- an artifact of this scene/controller/recording rather than the simulator | turning tied to the commands or to the hand moving | hand ≤ 0.11 °/s in the hold (runs/as_is log, body_vel_ang of the hand, phase 1); same commands, same state, only noslip switched: −2.84 vs 0.000 °/s and back (toggle_on.json, toggle_off.json); seed 0 also turns 3.28° (probes/s0_base.json) | refuted
- the real system would do the same | the turn needing more friction than available, or real contacts creeping at constant speed | sticking needs T/N = (s1+s2)/(2h) ≤ 0.951, the fingers offer μ̄_k ≥ 1.794 (review_checks.json); Coulomb sliding needs friction = μN, the pad slides at 0.19–0.34 μN; without enough friction a real block snaps until wedged [S10] in about 20 ms (estimate: eq. (1) of the explanation with a 10 % moment excess and I_C 2.30e-5 kg m²) | refuted
- noslip works through the finger joints' frictionloss, not the contacts | no effect of noslip once frictionloss is 0 | frictionloss 0: 14.64° in the hold; plus noslip: 0.04° (probes/s1_fl0.json, probes/s1_fl0_noslip10.json) | refuted
- the pads' soft contact parameters are the cause (P2) | a stiffer or default solref removes the turn | 2.25 °/s (0.02 1, same state) and 1.93 °/s (0.004 1, whole episode) (probes/toggle_padsolref.json, probes/s1_stiff.json) | refuted
- too small an impratio is the whole cause (P3) | some impratio that stops it | impratio 1000 still 0.074 °/s; impratio 1: slips 13.8° in 0.5 s (probes/s1_imp1000.json, probes/toggle_impratio1.json) | refuted

## reproduce
```bash
PY=$(python3 pjl/run.py --python)
CASE=pjl/cases/cube_lifting-R01
$PY pjl/run.py --seed 1 --out $CASE/runs/as_is --base $CASE/base.diff
$PY pjl/run.py --seed 1 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$PY pjl/video.py $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 5.0 --t1 13.85 --labels "as is" "corrected"
$PY pjl/video.py $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam top --t0 5.0 --t1 13.85 --labels "as is" "corrected"
# per-finger forces and geometry, every 0.05 s
for r in as_is corrected; do CAP=3G pjl/capped.sh $PY $CASE/scripts/forces.py $CASE/runs/$r/log/seed_0001 --times 5.7 11.0 --series $CASE/evidence/forces_$r.json; done
# same-state toggles at t = 10.0 s (exports from the two run.json files)
EA=$(python3 -c "import json;print(json.load(open('$CASE/runs/as_is/run.json'))['export'])")
EC=$(python3 -c "import json;print(json.load(open('$CASE/runs/corrected/run.json'))['export'])")
MUJOCO_GL=disabled PYTHONPATH=$EA SIM_ROOT_ROBOSUITE=$EA CAP=3G pjl/capped.sh $PY $CASE/scripts/toggle.py --seed 1 --t-switch 10.0 --to 10 --out $CASE/evidence/toggle_on.npz
MUJOCO_GL=disabled PYTHONPATH=$EC SIM_ROOT_ROBOSUITE=$EC CAP=3G pjl/capped.sh $PY $CASE/scripts/toggle.py --seed 1 --t-switch 10.0 --to 0 --out $CASE/evidence/toggle_off.npz
for v in 1 100; do MUJOCO_GL=disabled PYTHONPATH=$EA SIM_ROOT_ROBOSUITE=$EA CAP=3G pjl/capped.sh $PY $CASE/scripts/toggle.py --seed 1 --t-switch 10.0 --param impratio --to $v --out $CASE/evidence/probes/toggle_impratio$v.npz; done
MUJOCO_GL=disabled PYTHONPATH=$EA SIM_ROOT_ROBOSUITE=$EA CAP=3G pjl/capped.sh $PY $CASE/scripts/toggle.py --seed 1 --t-switch 10.0 --param padsolref_timeconst --to 0.02 --out $CASE/evidence/probes/toggle_padsolref.npz
# whole-episode probes (as-is export)
for p in "1:base:" "1:padsolref:padsolref=0.02,1" "1:allsolref:padsolref=0.02,1 fingersolref=0.02,1" "1:stiff:padsolref=0.004,1 fingersolref=0.004,1" "1:imp1:impratio=1" "1:imp100:impratio=100" "1:imp1000:impratio=1000" "1:noslip10:noslip=10" "1:noslip3:noslip=3" "1:fl0:fingerfrictionloss=0" "1:fl0_noslip10:fingerfrictionloss=0 noslip=10" "0:base:" "0:noslip10:noslip=10" "34:base:" "34:noslip10:noslip=10"; do sd=${p%%:*}; r=${p#*:}; n=${r%%:*}; s=${r#*:}; MUJOCO_GL=disabled PYTHONPATH=$EA SIM_ROOT_ROBOSUITE=$EA CAP=3G pjl/capped.sh $PY $CASE/scripts/probe.py --seed $sd --set $s --out $CASE/evidence/probes/s${sd}_$n.json; done
# numbers for eqs. (2a)–(5), finger slide rate, solver rows at 11.0 s
MUJOCO_GL=disabled CAP=3G pjl/capped.sh $PY $CASE/scripts/review_checks.py $CASE $CASE/evidence/review_checks.json
# plots and the explanation page
$PY $CASE/scripts/plots.py $CASE $CASE/evidence/plots
python3 $CASE/scripts/build_explanation.py $CASE
```
Note: `base.diff` was created by this Investigator as an empty file, because the case directory did not exist at launch and there is no `pjl/current.diff` (README, step 2).
