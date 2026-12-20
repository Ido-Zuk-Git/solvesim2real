# Ruling nut_assembly-R01

## reran
First launch (runs/judge/rerun.sh, rerun.log): `$RUN --seed 0` as is and with `--diff demo.diff` (outputs in runs/judge/as_is, runs/judge/corrected), `$VIDEO` key clip, plot_j5.py, j5_stats.py for the as-is, corrected and both armature_franka versions over the 20 seeds, j5_summary.py, generality.py. As-is and corrected state hashes identical to the Investigator's runs (as is matches baseline, 2/2 nuts; corrected 0/2 nuts); j5_seed0.txt, generality.json and key.mp4 byte-identical; all j5_summary.txt numbers identical. My own PR 878 test (runs/judge/alt.sh, alt_summary/summary.txt) gives exactly the numbers now in evidence/j5_stats_pr878_inertials*.json and j5_summary.txt. Second launch: rendered the revised explanation.html (runs/judge/r2_light, r2_dark, r2_phone, r2_open-details) and re-checked every review.md item.

## explanation_check
errors found
returned to the Investigator: yes
- all eleven review.md items are fixed: Figure 1 now to scale with both nuts and pegs, joint-5 axis â_5 drawn with its positive direction plus an along-axis inset with the sense of τ_5 and q_5, values and units complete, legible at phone width; one subscripted spelling throughout; plot label and caption corrected; Step 1 follows [S1]; the PR 878 test is in §6, §7, §9 and the roadmap; §8 no longer reads the success count as evidence; robot.py:573–574 cited
- runs/reader: the first-year reader test was not run again after the return fixes (reader-01/02 and response.md predate them); the fixes were checked here by my own cold read and renders only
- #physics table: every joint's Franka limit is labelled τ_max, but τ_max is defined as joint 5's limit only; should read "Franka limit (N·m)"
- #physics Step 5 dir: "torque the real joint cannot produce" is stronger than Step 1's own wording (the maker's rated maximum); should say "torque beyond the maker's rating"
- #map Figure 1(d): "3.21·10 ⁻5" renders with a gap before the exponent (cosmetic)

## sources_check
- S1 | confirmed (FER and FR3 τj max 87×4, 12×3 N·m, under "recommended conditions"; dτj max 1000 N·m/s a "necessary condition")
- S2 | confirmed (joint5 effort 12.0)
- S3 | confirmed (joint5 effort 12.0)
- S4 | confirmed (joint 5 motor_inertia 3.211626e-5 kg·m², gear_ratio 80; joints 1–4: 120)
- S5 | confirmed (default forcerange −87 87; actuators 5–7 −12 12)
- S6 | confirmed (issue mainly about fingertip inertia; its last paragraph asks whether joint 5's ±80 is intentional; open, no reply)
- S7 | confirmed (PR 878 open; armature and inertials from Franka; joint-5 limit untouched)
- S8 | not opened: used only for the dropped part P3

## alternatives_tried
- the excess is an artifact of robosuite's placeholder link inertias and armature together (not only the armature) | PR 878's inertials and armature applied in my clone, limit 80 and 12, 20 seeds (runs/judge/pr878_inertials.diff, alt.sh, alt_summary/summary.txt) | refuted: peak |τ_5| 3.3/12.2/80.0 N·m, above 12 N·m in 11/20 seeds, start-up peaks 12.1–19.8 N·m; the size of the excess depends on the inertias, the 80 N·m limit lets it happen with either
- the clip is not where the limit applies (e.g. a second clip elsewhere, or gear ≠ 1) | read robot.py:573–574, controller.py:274, compiled actuator gear 1.0; corrected runs peak exactly 12.0 N·m | refuted
- the 80 is an intentional choice recorded in the history | git log of robot.xml: the value dates from the original file, no comment or commit message explains it | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | logged |τ_5| reaches 72.98 N·m (seed 0) and exceeds Franka's rated 12 N·m in 20/20 seeds, median peak 57.2 N·m, also after t = 0.5 s |
| Q2 | yes | with the demo correction |τ_5| peaks at exactly 12.0 N·m in 20/20 seeds, the maker's value [S1][S2][S3] that joints 6–7 already use |
| Q3 | yes | demo.diff changes only the joint-5 ctrlrange; re-runs reproduce the as-is excess and its removal; the code clips torques to ctrlrange |
| Q4 | yes | an 80 N·m limit on a 12 N·m drive, next to 12/12 on joints 6–7 sharing that drive, predicts torques no real wrist can rate |
| Q5 | yes | wrist torque six times the rating changes how fast the hand turns; policies trained with it can rely on it; holds with Franka's inertias too (11/20) |
| Q6 | no | no doc, comment or reply gives 80 N·m; the file's comment says "physical limits"; issue 853 unanswered; PR 878 leaves it |
| Q7 | yes | intent, scene artifact, real behaviour, armature-only, armature plus inertials (my test), other variant and clip-not-applied all refuted by logged runs or code |

## overall
bug

## deciding_reason
The Panda model gives joint 5 a ±80 N·m torque limit where Franka rates the joint at 12 N·m. The simulated wrist uses torque above 12 N·m in every seed, and it still does in 11 of 20 seeds with Franka's own inertias. Setting the limit to 12 N·m is the only change, and it removes the excess.

## open_doubts
How large the gap is depends on robosuite's placeholder armature and link inertias (median peak 57.2 N·m now, 12.2 N·m with PR 878's values). The effect on closed-loop policies is not measured; the open-loop replay cannot show it. The reader test was not re-run after the final fixes.
