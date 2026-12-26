# Ruling peg_insertion-R01

## reran
All `## reproduce` commands, outputs in runs/judge/. contact.csv, tilt_test.csv and arm_model.md are identical to the case; flips at 0.62 and 0.70 give the same 16 of 20 (harmless 3 of 40); key.mp4 and the angle videos were rebuilt, and key.mp4 shows what its caption says.
The flip test at 0.5 was run on unused seeds instead of 0-9 (see `## flips`). Seed 3 forces were measured again with my own script (runs/judge/fig1.py): 24.67 N / 33.49 N = 0.737 at 10.0 s, s = 43.55 mm.
demo.diff changes only the sliding friction of the peg class and the four plate boxes; `## bug_location` matches the code.

## explanation_check
correct
returned to the Investigator: no
- map (cosmetic, not an error): the whole-force diagonal in Figure 1(b) has no arrowhead or label, and the pull arrow in (a) has no value; the caption explains the first in words.

## sources_check
- S1 | confirmed (eq. 5.1; wood on wood 0.5 static, 0.3 kinetic)
- S2 | confirmed (clean dry wood 0.25 - 0.5; oak parallel grain 0.62 / 0.48; aluminum 1.05 - 1.35)
- S3 | confirmed (0.70 / 0.48 at 18 % moisture, about 50 % above the values at 12 %; its review of other studies gives static values up to 0.71)
- S4 | confirmed (default 1 0.005 0.0001; element-wise maximum by default)
- S5 | confirmed (board with a square hole, long peg; no material). Not cited by the case: docs/algorithms/sim2real.md:18 says friction and other parameters "do not fully capture real-world dynamics"; see Q6.
- S6 | confirmed in substance: my search now gives 29 / 14 / 2 results. New since the case: open pull request 888 lowers torsional friction in other models, says sliding friction is unchanged, and does not touch this peg or plate.
- S7 | confirmed (joint5 effort 12.0)

## alternatives_tried
- Real wood is rougher than the cited values | friction 0.8, above every wood value found, panda seeds 0-9: 8 of 10 succeed against 3 of 10 as is; 0.9: 6 of 10 (runs/judge/probe) | refuted
- The peg's 1 mm contact margin causes the sticking | margin 0, panda seeds 0-9: 3 of 10, the same seeds as as is | refuted
- The 2 ms time step causes the sticking | time step 1 ms, panda seeds 0-9: 3 of 10, the same seeds as as is | refuted
- The parts could be another rigid material | S2: steel 0.5 - 0.8, polystyrene 0.5, plexiglas 0.8, all below 1; only bare aluminum exceeds 1, and the parts have density 1000 kg/m3 and wood textures | refuted
- Seed 3 is a special case | seed 17, logged: stuck at ratio 0.79 as is; with 0.5 it slides at median ratio 0.475 and goes in at 4.0 s (runs/judge/an17, s17.mp4) | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The tip rests at a friction ratio of 0.737 (seed 3, 10.0 s); dry wood holds at most 0.62 and moist timber about 0.70. |
| Q2 | yes | With 0.5, the top of the dry range, the peg slides at the wood limit and goes in; the tilt test slides at 27 instead of 46 degrees. |
| Q3 | yes | Only the sliding coefficient changes, and the stuck state disappears in all 16 as-is failures of seeds 0-9 and in my logged seed 17. |
| Q4 | yes | A coefficient of 1 on two wood-textured parts predicts sticking up to 45 degrees, about twice the tangent of real dry wood. |
| Q5 | yes | Sliding contact decides this task, the value is about twice the published one, and results still change at 0.62 and 0.70. |
| Q6 | no | The value is an unexplained default in the simulator's own model files; the documentation has only a general remark that friction is approximate and never states or justifies 1 here. |
| Q7 | yes | The case's alternatives hold up on re-running, and my own (rougher wood, margin, time step, other materials, special seed) are refuted. |
| Q8 | yes | My test on unused panda seeds 10-39 gives the verdict flips; the first 20 runs alone were unclear, see flips. |

## flips
10 of 30 results change (0 success to failure, 10 failure to success); a harmless change flips 2 of 60: flips
This is panda seeds 10-39 and is an extension. The first test (seeds 10-19, panda and sawyer) gave: 6 of 20 results change (0 success to failure, 6 failure to success); a harmless change flips 5 of 40: unclear.
The rule to extend once, to all remaining unused seeds, was written in runs/judge/notes.md before the extension ran. All unused runs pooled: 13 of 40 against 6 of 80 (one-sided Fisher p = 0.0007). Sawyer 10-19 alone: 3 of 10 against 4 of 20, not significant.

## overall
bug

## deciding_reason
The stuck contact needs more friction than any wood value found, only because the model files leave sliding friction at 1; lowering that one number to a wood value frees the peg and changes results on seeds the case did not use.

## open_doubts
- robosuite names no material; wood is inferred from the textures. For bare aluminum a value near 1 would be right.
- The effect on unused seeds (13 of 40) is smaller than on the case's seeds 0-9 (16 of 20), largely because more of the unused runs already succeed as is.
- With robosuite's own looser success check the case counts 5 changed results of 20, not 16.
- The demo changes the default of every cylinder; where the value belongs is for the Corrector.
