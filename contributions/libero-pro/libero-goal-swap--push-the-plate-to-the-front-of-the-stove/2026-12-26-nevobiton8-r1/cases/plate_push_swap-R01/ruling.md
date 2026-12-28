# Ruling plate_push_swap-R01

## reran
Over two launches (outputs in `runs/judge/`; details in `runs/judge/notes.md`):
- Seed 25 as is and corrected, `fingers.py`, `moment.py`, `demos.py`, key video: the numbers equal `evidence/` (largest gap 31.28 / 0.09 mm; push on finger 1 21.24 N; linked openings 32.71 / 32.72 mm; 50 of 50 demonstrations above 10 mm).
- `flip.py` on unused seeds: swap 34-49 (flips) and object variant 14-19 (0 of 6, harmless 0 of 12: unclear).
- `force_limit.md` in part, seeds 4, 9, 12, 13, 14: link 5 of 5, link with halved motors 4 of 5, as in the case.
- Hand-to-plate distances of `lag.json`, recomputed from my own logs with my own script: equal.
- Seed 25 with pull request 878 and kp 600: largest gap 41.77 mm, identical to `fingers_pr878.json`.
Not re-run: the flips on seeds 0-33 beyond those above, the other runs of `pr878.md`, the videos from the other cameras.

## explanation_check
errors found
returned to the Investigator: yes
- map: in Figure 1(b) the motor force on finger 2 is drawn outwards (opening) and labelled P2 = 0.2 N. The log gives 0.2 N towards the centre (closing), so the arrow should point inwards and the label read -0.2 N, as the notation table and the expander of step 4 correctly say. Found only after the return. The force is practically zero and no step of the argument uses it, so the claim does not rest on it.
- The five items of `review.md` are all fixed; the reader test was re-run and answered.

## sources_check
- S1 | confirmed: one motor drives both jaws through one output train, "advantageously" a toothed belt; it does not name the product, as the case says
- S2 | confirmed: finger_joint2 is a mimic of finger_joint1
- S3 | confirmed: joint equality of the two fingers with the quoted solref and solimp, and the "split" tendon
- S4 | confirmed: one gripper width
- S5 | confirmed: continuous grasping force adjustable 30-70 N, travel span 80 mm, 50 mm/s per finger; nothing on the resistance of the open hand
- S6 | confirmed by my own search: no issue about a link of the Panda's fingers; pull request 878 open and about inertias

## alternatives_tried
- Stronger fingers would do as well as a link | `flip.py --push`, 7 failing seeds (`runs/judge/probe/pushes.md`): no link, 40 N and 2000 N/m per finger: 0 of 7 succeed; link with only 5 N and 250 N/m per finger: 5 of 7 | refuted
- The flips on seeds 0-33 are an accident of the seeds on which the defect was found | seeds 34-49 (`runs/judge/flips/flips.md`): 5 of 16 against 2 of 32 | refuted
- A flip comes from an error that the correction adds | seed 39 watched and measured (`runs/judge/s39.mp4`): as is finger 1 folds (gap up to 36.9 mm); linked the gap is 0.09 mm and the run succeeds. Seed 35, lost with the link: the plate jams, no artefact seen | refuted
- The finger gap is only a consequence of the arm's wrong inertia | seed 25 with pull request 878 and kp 600: gap up to 41.8 mm | refuted for the gap
- The effect on success needs the arm's wrong inertia | pull request 878 and kp 600, seeds 34-49 (`runs/judge/p878_link_34_49/pushes.md`): 16 of 16 succeed with and without the link | not refuted; it limits how far Q8 carries, not whether the bug is real (see open_doubts)

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | one finger is pushed to 9.1 mm while the other stays at 40.2 mm; the real hand has one motor for both fingers |
| Q2 | yes | with the link the openings agree within 0.09 mm, as the one-motor drive and Franka's own description require |
| Q3 | yes | the only change is one joint equality, and it removes the gap; stronger fingers without the link rescue none of 7 failing seeds |
| Q4 | yes | two separate finger motors and no link, read alone, predict that an uneven push moves one finger only |
| Q5 | yes | an uneven load on the fingers is ordinary in manipulation, and the force balance matches the log within 0.03 N |
| Q6 | no | no statement of intent found; three other gripper models share the omission, but the Panda has one gripper command and one real motor |
| Q7 | yes | controller, weak fingers, scene sensitivity, real behaviour, the arm's inertia and an unreal correction are each refuted as causes of the gap |
| Q8 | yes | my own test on unused seeds 34-49 gives flips, 3 results gained and 2 lost |

## flips
5 of 16 results change (2 success to failure, 3 failure to success); a harmless change flips 2 of 32: flips

## overall
bug

## deciding_reason
The model gives the two fingers of a one-motor hand separate motors and no link, so a plate folds one finger alone. One joint equality removes this and changes results more often than a harmless change does, also on seeds the case had not used.

## open_doubts
- The effect on success is shown for the current version only. With pull request 878 (still open) and arm gain kp 600, all 50 seeds succeed with and without the link (0-33 in the case, 34-49 in my run); with kp 450 the case's test is unclear. The finger gap itself remains.
- The direction is mixed on the unused seeds: 3 gained, 2 lost (35 and 45; 45 also fails under one harmless change). Seeds 17-33 alone are unclear, and the object variant shows no change on 20 seeds.
- The resistance of the real open hand is unpublished. The linked pair now has 2 x 20 N; the Corrector must settle this and look at the other hands with two untied finger motors.
