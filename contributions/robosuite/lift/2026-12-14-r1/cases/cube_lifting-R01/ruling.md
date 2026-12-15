# Ruling cube_lifting-R01

## reran
First launch: every `## reproduce` command except the videos and `build_explanation.py` (which writes to a fixed path), outputs redirected to `runs/judge/`. `run.py --seed 1` as is and with `demo.diff`: state hashes and log digests equal to the Investigator's (as is matches the baseline; cube 99.74 / 99.80 mm). `forces.py` JSONs byte-identical; `toggle.py` (noslip on/off, impratio 1/100, pad solref) and all 15 `probe.py` runs identical in value to `evidence/` (toggle JSON key names differ only: evidence made by an earlier toggle.py). Second launch: `review_checks.py` → `runs/judge/evidence/review_checks.json` identical to the evidence; `plots.py` → `runs/judge/evidence/plots2/` byte-identical. Own checks: hand |ω| ≤ 0.11 °/s in the hold; solver converged (Newton, ≤ 7 iterations); model options and contact parameters as stated. All numbers in case.md match.

## explanation_check
errors found
returned to the Investigator: yes
- algorithm | Â (table, Figure 5, eq. 7) is called the inverse inertia the friction row sees, value 0.686 m s⁻² N⁻¹. MuJoCo 3.9.0 `mj_makeImpedance` sets the elliptic friction R = R_n/impratio and then rewrites diagApprox so that R = (1 − d)/d · diagApprox, so 0.686 = 13.71/20 is a back-computed number. The true diagonal of J M⁻¹ Jᵀ for that row at 11.0 s is 39.5 m s⁻² N⁻¹ (runs/judge/true_A.py). Hence the middle form of eq. (7), (1 − d)/d · a₀/b with d the impedance, does not depend on ρ and contradicts eq. (8). The valid form is v = R a₀/(A b) with the true A. The qualitative conclusion (v ≠ 0 whenever R > 0) and the 1/ρ scaling (tested: factor 4.6 against 5) still hold.
- physics | T_p,k (eq. 5) is defined only in the table text. It is not drawn, and no numbered relation such as T_k = T_p,k + T_b,k ties it to T_k.
- physics | Small label collisions: in Figure 3 "P₂" crosses the cube's top edge, and in Figure 4 "F₁" sits on the face line (light, dark, phone). Both stay readable.
- sources | S4 is quoted as "suppresses the contact slip that is inherent to soft-constraint models". The page actually says "Because the soft-constraint formulation allows slow slip in sticking friction dimensions, NoSlip suppresses it": same substance, not verbatim.
- All 10 items of review.md were re-checked. Items 1, 2 and 4–10 are fixed. Item 3 is fixed except for T_p,k (above).

## sources_check
- S1 | confirmed: Overview "Softness and slip" quotes verbatim ("cannot be avoided", Newton + elliptic + large impratio "the recommended way of reducing slip", NoSlip "for situations where stronger slip suppression is required", "may become less robust")
- S2 | confirmed: noslip_iterations default 0 disables NoSlip; impratio reduces slow slippage without guaranteeing sticking
- S3 | confirmed: eq. a1 + d(bv + kr) = (1 − d)a0, b = 2/(d_w·timeconst), "Slow slippage … This is expected behavior"
- S4 | confirmed: R = (1 − d)/d · Â, friction rows pure damping, NoSlip dual pass re-solves friction rows with R = 0. The quoted phrase is a paraphrase (see explanation_check). The page also warns that it "can occasionally cause instabilities in complex multi-contact systems"
- S5 | confirmed: "set R[1] = R[0]/impratio" (3.3.0 and 3.9.0). In 3.9.0 it is followed by "adjust diagApprox so that R = (1-imp)/imp * diagApprox"
- S6 | confirmed: issue #3328, creep ∝ 1/impratio, noslip 10 reduces it about 110×, maintainer "This is WAI"
- S7 | confirmed: no "noslip" in sim/robosuite. GitHub issue/PR search: "noslip" 0 hits, "slip" 2 unrelated, "impratio" only in pasted XML. impratio since db4a44ff
- S8 | confirmed: Franka Hand manual §5.1 grasping force (continuous) 30–70 N; fingertip material not stated
- S9 | confirmed: UF static friction table 0.95 / 0.7 / 0.7 / 0.4
- S10 | confirmed qualitatively (Berkeley report version): squeeze rotates the part to reduce its diameter; jaw friction can wedge it. No speed given; the 20 ms is labelled an estimate

## alternatives_tried
- solver not converged | same-state toggle at 10.0 s, tolerance 1e-15, iterations 1000 (runs/judge/toggle_opt.py → alt/tol.json): 2.8396 °/s, unchanged | refuted
- timestep too large | same-state dt 0.5 ms (alt/dt05.json): 3.01 °/s | refuted
- integrator (Euler damping) | implicitfast (alt/implicitfast.json): 2.8396 °/s | refuted
- finger-body contacts sliding legitimately drive the turn | body contacts are on their cone (ratio 0.99999988) but the pad slides at 0.19–0.34 of its bound. A rigid finger contact pair cannot slide unless the pad does, so Coulomb would require pad friction = μ_p N_p | refuted
- noslip acting through equality or other non-contact rows | NoSlip re-solves friction rows only [S4]; frictionloss tested by the Investigator (s1_fl0_noslip10.json) | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | Motionless grasp, cube turns steadily at −2.84 to −3.12 °/s (25° in 8 s) while the pad slides at 1.19 mm/s using only 0.19–0.34 of its friction bound; Coulomb sliding needs the full bound, and sticking is possible (0.951 ≤ 1.794) |
| Q2 | yes | Corrected: ψ 28.9 → 28.8°, pad slip 0.02 mm/s at 0.50 of the bound, required 0.993 < μ̄ 1.765. A Coulomb contact that can hold sticks (textbook law; S10 for squeezed parts) |
| Q3 | yes | demo.diff adds only noslip_iterations; from bit-identical states at 10.0 s, off→on stops the turn (0.000 °/s) and on→off restarts it (−3.23 °/s); re-run identical |
| Q4 | yes | noslip off with soft friction rows predicts, from MuJoCo's own documentation, a steady slip under any persistent tangential load such as a squeezed, misaligned object |
| Q5 | yes | Held objects that rotate in a still grasp corrupt in-hand pose for any grasp-and-place policy. The argument rests on the toggle and the Coulomb bound, not on the Â value that is wrong in the explanation |
| Q6 | no | MuJoCo documents slow slip as expected and offers NoSlip; robosuite's global base.xml (all models, not a scene setting) leaves it off with no documented choice about the residual 2.84 °/s (README rule 8: then robosuite's defaults are the level) |
| Q7 | yes | Investigator's six alternatives re-checked; own tests of solver tolerance, timestep, integrator and finger-body sliding all refuted |

## overall
bug

## deciding_reason
From identical states, switching only the no-slip pass starts and stops a steady 3 °/s turn of a held cube whose pad slides at a quarter of its Coulomb bound, which dry friction forbids. robosuite's global options leave that pass off without any documented reason.

## open_doubts
MuJoCo recommends exactly robosuite's route (Newton, elliptic, large impratio) over NoSlip, which "may become less robust". The human should weigh whether leaving NoSlip off is a defect or a defensible trade. impratio 1000 already cuts the creep to 0.074 °/s, so a larger impratio is an alternative remedy for the Corrector. The real fingertip friction is unknown and the model's μ_p = 2 is high: with a real μ below 0.95 a real cube would first snap round, then stay put, so neither run matches that transient. The explanation's Â / eq. (7) error (above) is in the mechanism text only.
