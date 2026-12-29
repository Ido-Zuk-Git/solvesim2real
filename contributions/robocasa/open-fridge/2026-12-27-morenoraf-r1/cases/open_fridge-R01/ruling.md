# Ruling open_fridge-R01

## reran
First launch: every command of `## reproduce`, with outputs redirected to runs/judge/ (scripts/laneA.sh, laneB.sh, laneC.sh). Logged runs of seeds 2 and 0, as is and corrected: state hashes equal to the case's. Seeds 0, 2, 13 re-run fresh: same results. The case's flip tests were replayed with flip.py, which reuses finished runs of the shared cache: all counts equal. pull_*.csv, doors_*.jsonl, coast.json, demo_coast.txt, shelf_double.txt and both videos: byte-identical.
This launch: contacts.py on my own logged runs gives evidence/contacts.json byte for byte; explanation.html rebuilds byte for byte; page rendered light, dark, phone and with expanders open. The simulations and the flip test were not repeated.

## explanation_check
errors found
returned to the Investigator: yes
All seven items of review.md are corrected, and runs/reader/response.md answers every item of the reader run made on the return. Two minor errors remain; the claim rests on neither:
- gap (step 8, eq. (8)): at phone width the words "(largest pull, corrected)" are clipped and overlap the equation's number; the equation should be broken into two rows. The Why line under it says the same in words.
- roadmap (box 4): "the robot's pull, at most 24 N, opens the simulated door" mixes two runs: 24 N is the peak on the corrected door; the as-is door already moves at 14.5 N and the pull there later reaches 27 N. Step 8 and Figure 6 state this correctly.

## sources_check
- S1 | confirmed: Fig. 7 left, 13 appliances at about 15 to 35 N, middle value 25 N; Fig. 1 top, one refrigerator near 41 N, a few N from 5 degrees
- S2 | confirmed: door 1276*695*71 mm, 13.45 kg, food load 18.53 kg
- S3 | confirmed: 66.7 N
- S4 | confirmed: fresh-food door limits 60 to 87 lb
- S5 | confirmed: default density 1000, "the density of water"

## alternatives_tried
- The as-is success of seed 0 comes from the hand pushing the door again, not from coasting | contact impulses from the logs (evidence/contacts.json, reproduced on my runs: runs/judge/final/contacts.json) | refuted: the hand first brakes the door (-0.42 N m s), the door passes 1.414 rad untouched at 8.56 s, and the strong push starts at 8.58 s
- The flips are chance: seeds were chosen after seeing them flip | 26 pairs never corrected before, plan, seeds and diffs fixed before any run (runs/judge/notes.md, flips_pooled.json) | refuted by the fixed rule, at the smallest count that passes: 3 of 26 against 0 of 52, p = 0.034
- The new flips have nothing to do with the door's seal or mass | logged runs and single-part runs of seeds 41, 43 and French 29 (runs/judge/why_s, why_f, doors_*.txt) | refuted for 41 and French 29, which go through the mass (the released door coasts less far); not refuted for 43, a contact accident: the retreating hand drags the door shut
- The sizes were tuned to give flips | demo.diff is byte-identical to a file saved before the first corrected run | refuted
- The one model that writes density 1000 shows intent | Refrigerator048/model.xml | refuted: it is the engine's default, without a comment
- Upstream explains or intends the door | search of robocasa issues (fridge, refrigerator, gasket, density, frictionloss, door mass) | refuted: nothing found

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | A closed door opens at 1.4 to 2.9 N where 13 real appliances need about 15 to 35 N, and one door weighs 104 kg where a loaded real one of its size weighs about 25 kg. |
| Q2 | yes | Corrected doors open at 25.0 N and weigh 23 to 29 kg, the values of S1 and S2, with the food load inside the limits of S4. |
| Q3 | yes | demo.diff changes only seal torque and door density; the free-door equation predicts the corrected stop (1.3217 against 1.3213 rad), and swapping the inertias swaps the outcomes. |
| Q4 | yes | A hinge with 1 N m of friction and no closing torque, and solids filled at the density of water, predict a door that is too easy to open and too heavy. |
| Q5 | yes | A robot that pulls too weakly or lets go too early succeeds here and would fail on a typical real door; the argument is correct after the return, and the two remaining page errors are minor. |
| Q6 | no | No comment, document or issue explains it; the values are in the simulator's own model files and fixture code, not in the scene. |
| Q7 | yes | Every alternative to the claimed bug is refuted, the case's and mine; the accident in seed 43 bears on the size of the effect, not on the bug. |
| Q8 | yes | My pre-registered test on 26 unused pairs gives the verdict flips, at the smallest count that passes. |

## flips
3 of 26 results change (3 success to failure, 0 failure to success); a harmless change flips 0 of 52: flips

(Single door seeds 34-49 and French doors seeds 20-29, pooled as fixed before the runs, by flip.py's own rule in runs/judge/scripts/pool.py. Each scene alone is `unclear`: 2 of 16 and 1 of 10.)

## overall
bug

## deciding_reason
The door's missing seal and water-density mass are measured in the compiled models, contradicted by sourced values for real doors, and shown by a correction of only these two things to decide the outcome; the effect holds on seeds nobody had used, narrowly.

## open_doubts
- Q8 passes at the minimum. One flip fewer, or one harmless flip, would have been `unclear`. One of the three flips (seed 43) is a contact accident set off by the correction; without it the count is 2 of 26.
- The case's first test, seeds 17-33, gave 0 of 17. Its 3 of 34 is not a confirmation.
- No flip of my test comes from the seal alone. The evidence that the seal (P1) changes results is in the case's own seeds only (2, French 10 and 11).
- Scene A fails by 1.1 N (23.9 against 25 N); 4 of the 13 real appliances need less than that pull, so the robot might open those.
- One seal strength and one full food load stand for all refrigerators. The Corrector should not take them as general.
