# Ruling turn_off_stove-R01

## reran
First launch: both key runs (pretrain seed 8, as is and corrected; state hashes equal the case's), the videos, grip, moment, same_state, compare, coast, others, values and the variants of the key run and of the 70 N hand (some of these runs may come from the shared run cache): all match case.md. The case's own flips.sh was not re-run; my own flip test on other seeds replaces it (runs/judge/flips).
This launch: evidence/slip.py on both logs: output identical to evidence/slip_as_is.json and slip_corrected.json. The page was rendered again in light, dark, phone and open-details form.

## explanation_check
correct
returned to the Investigator: yes
- All items of review.md are corrected (sliding of finger 1, the inference of step 5, the condition in the roadmap, Figures 1, 4 and 6); the new numbers agree with the logs and evidence/same_state.json.
- Minor, not an error: the claim line of step 8 says "changing only the coefficient", while the 35.0 N and 78.2 N also carry the correction's contact type and softness; the caption of Figure 6 says so and gives the coefficient alone (34.5 N).
- Minor: the wording fixes made after reader run 4 were rendered and checked by me, but not read again by the reader.

## sources_check
- S1 | confirmed
- S2 | confirmed: Table II, static coefficients of twelve silicone pads on acrylic
- S3 | confirmed
- S4 | confirmed: the pull request says the stove's similar values are not changed there
- S5 | confirmed: higher priority wins, otherwise the element-wise maximum
- S6 | confirmed
- S7 | confirmed; a patent, not a measurement; the case uses it only to leave the joint's dry friction as it is
- S8 | confirmed: continuous grasping force 30 to 70 N

## alternatives_tried
- the result depends on the exact choice of 0.8 | 30 seeds the case did not use: 0.76 changes 12, 0.84 changes 10, 1.2 changes 9 (7 success to failure, 2 failure to success), against 10 with 0.8 (runs/judge/push/pushes.md) | refuted
- the added inertia, not the friction, causes the changes | same 30 seeds: inertia alone changes 1, friction alone 22, both 10 (runs/judge/push/pushes.md) | refuted; the inertia matters through its interaction with the friction
- the flips come from an error the correction adds, not from the grip | flipped seed pretrain 26 watched and measured: as is 98 % of the turning torque comes from contacts above 1.71 and the knob ends at 19.9 deg; corrected, the fingers slide on the knob and it ends at 44.9 deg (runs/judge/evidence/s26.mp4, s26_as_is.json, s26_corrected.json) | refuted
- the oven door pulls the fingers off the knob | in the corrected key run the door starts to move at 10.49 s, after the fingers begin to slide at about 10.4 s (runs/judge/scripts/door.py) | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | At 10.8 s fingers pressing with 1.35 N and 20.7 N carry friction of 100 and 7.7 times their normal force and pull with 274.6 N; the best measured pad reaches 1.71 at 12.5 N |
| Q2 | yes | Corrected, friction never exceeds 0.8 of the normal force, inside the measured range (0.3 to 1.7), and the added inertia is close to a real knob's instead of thousands of times larger |
| Q3 | yes | The diff changes only the knobs; in the same state the coefficient alone takes the pull from 274.6 N to 34.5 N, and the carried contact settings alone change nothing |
| Q4 | yes | A coefficient of 100 with the larger-value rule predicts a glued knob before any run |
| Q5 | yes | Grips that hold only through the coefficient of 100 are in the demonstrations a policy learns from and would slip off a real knob; the corrected page now argues this without error |
| Q6 | no | No reason for 100 or for an inertia of 1 kg m2 in code, documentation, issues or pull requests; the values sit in the simulator's own stove models, not in this scene |
| Q7 | yes | The eight alternatives of the case and four of mine are refuted by tests |
| Q8 | yes | My test on 30 unused seeds: 10 results change, 0 of 60 with a harmless change |

## flips
10 of 30 results change (9 success to failure, 1 failure to success); a harmless change flips 0 of 60: flips

## overall
bug

## deciding_reason
Every stove knob carries a friction coefficient of 100 that wins over any finger; without it the same grips slide off the knob, and a third of the results change on seeds the case did not use.

## open_doubts
The friction of the real fingertips on a real stove knob is not measured: 0.8 is an estimate within published values, and the number of changed results depends on it (9 of 30 at 1.2 on my seeds, but 4 of 30 on the first third). The added inertia of 0.0005 kg m2 and the unchanged dry friction of the joint (0.75 and 1 N m) are not backed by a data sheet either. Friction and inertia partly cancel (22 changes with friction alone, 10 with both), so a fix should set both. Ovens and toasters may carry the same values; not tested here.
