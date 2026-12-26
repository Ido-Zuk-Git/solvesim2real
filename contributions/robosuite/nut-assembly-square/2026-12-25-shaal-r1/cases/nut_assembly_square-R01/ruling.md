# Ruling nut_assembly_square-R01

## reran
First launch (`runs/judge/reproduce.sh`): seeds 4 and 7, as is and corrected: state hashes equal the case's; `page_numbers.md`, `grip_test.md`, `balance_*.json` and the diffs are byte-identical.
This launch: `grip_force.py` and `variants.py` on the case's run data and `mkgrip.sh`: outputs byte-identical.
Own flip tests on seeds 20-29, both placements: at the simulated grip force (`runs/judge/flips/`), and at 30 N and 70 N per pad (`runs/judge/grip_new.sh`).
Not re-run: the angle videos, `build_page.py`, the 400 variant runs, and the case's own 320 grip-force flip runs (only their reduction was repeated).

## explanation_check
correct
returned to the Investigator: yes
- all 8 points of `review.md` are fixed; no error remains that the claim rests on
- alternatives, grip-force row (wording only): the excess torque that "remains over the whole real range" was measured at 70 N in seed 7, not in seed 4 (0.34); the row gives both numbers
- the last reader run (reader-04) predates the final edits of the page; its items are all answered

## sources_check
- S1 | confirmed: quote, default 0.005 and element-wise maximum, in the 3.9.0 documentation
- S2 | confirmed: rubber tip 17.5 x 15.2 x 18.5 mm
- S3 | confirmed: appendix, eq. (14)
- S4 | git history confirmed (2018-10-26 and 2020-02-08); the issue tracker was not searched again
- S5 | confirmed: solids on rubber, static 1.0 to 4.0
- S6 | confirmed: grasping (continuous) force adjustable, 30-70 N; the manual line does not say per finger or total

## alternatives_tried
- the real hand grips harder, so the correction would not matter for it | flip tests at 30 N and 70 N per pad on seeds 20-29, both placements (`runs/judge/grip_new.sh`) | refuted at 30 N: 5 of 20 change, harmless 0 of 40, flips; at 70 N 2 of 20 change, harmless 0 of 40, unclear. The coefficient itself stays 13.3 times too large at any force (eq. 6)
- the scene flips at any change of friction, not only of the twisting coefficients | 5 % change of the pads' sliding friction on seeds 20-24, both placements (`runs/judge/flips_slide/`) | refuted: 0 of 20 change
- the 0.3 m acts mainly at the peg, not in the grip | episode sets counted from `runs/var` | refuted: correcting the pad contacts alone gives 6 of the 8 changes, the peg contact alone 2; both contribute

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | at 6.65 s the pads give 1.88 and 2.02 times, and up to 2.88 times, the largest torque friction allows at their own normal force; still 1.28 with the real tip size and friction 4.0 |
| Q2 | yes | corrected, the pads stay at or below 0.99 of the ceiling, and the bench grip gives 0.31 N m against 0.38 N m for even pressure (as is 3.96 N m) |
| Q3 | yes | the diff changes only the twisting coefficients of the nut and the pads; the excess torque disappears in the scene and in the bench test |
| Q4 | yes | a contact patch 300 mm wide on a 16 mm pad predicts a grip that resists twisting far too strongly |
| Q5 | yes | the coefficient is 13.3 times what the pad can give at any grip force, so grasps hold crooked parts that would turn; shown at the simulated force and at 30 N |
| Q6 | no | the values are in robosuite's own model files; MuJoCo documents the number as a patch diameter with default 0.005 m, and no reason for 0.3 m was found |
| Q7 | yes | grip force, pad size, friction, few contact points, choice of small value, peg contact, scene sensitivity and documentation were each tested; none explains the excess torque |
| Q8 | yes | 5 of 20 results change on seeds the case did not use, 0 of 40 with a harmless change: flips |

## flips
5 of 20 results change (1 success to failure, 4 failure to success); a harmless change flips 0 of 40: flips

## overall
bug

## deciding_reason
The twisting coefficient is a length that should match the contact patch. It is 0.3 m on a 16 mm pad, 13.3 times the friction ceiling at any grip force.
The pads use this excess in the logs, only the coefficient was changed to remove it, and the change flips results on new seeds, also at a real grip force of 30 N.

## open_doubts
- At 70 N per pad the effect on results is not established: 2 of 40 in the case and 2 of 20 in my test, each unclear. Pooled by hand, 4 of 60 against 0 of 120 gives p = 0.011, but the pooling was decided after seeing the parts.
- The simulated grip force (about 15 N per pad) is itself below the real 30-70 N. That is a separate matter, and it raises the number of results this bug changes.
- The direction differs between seed sets: mostly success to failure on seeds 0-19, mostly failure to success on seeds 20-29. The correction changes results; it does not simply make the task harder.
- The real friction of the rubber tip is unpublished; 0.005 m is MuJoCo's default, not a measured value (0 to 0.005 m give identical results).
- Seven other objects with 0.3 m and the Jaco hand with 0.5 m were not tested.
