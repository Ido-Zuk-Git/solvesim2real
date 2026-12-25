# Ruling two_arm_lift-R02

## reran
Over both Judge launches, with outputs redirected to `runs/judge/`: the as-is and corrected runs (state hashes of seeds 0-9 equal), `flip.py` on the case's seeds 0-9 (same line), cloud, miss, 1 um gap, solver, peak, series, layout, torque, controls, lift_push, and the evidence added after the return (`rerun2.sh`: drag, hands, hands_time, noair). All match case.md; the .md files compared are byte-identical, and so is the re-made key.mp4.
Not re-run: the angle videos.
demo.diff adds only the one exclude pair; both bug_location lines are right; base.diff is empty.

## explanation_check
errors found
returned to the Investigator: yes
- All nine items of review.md are fixed. Figures checked again in light, dark, phone and opened views; equations (1)-(9), units and numbers agree with the evidence. One small wording error remains, and the argument does not rest on it:
- open | "removing only this contact removes the miss" is too strong | the miss gets smaller (seed 2: 24.1 to 12.5 mm and 22.6 to 14.7 mm), and seeds 0 and 1 still miss by 21.3 and 22.0 mm, as Table 2 on the same page shows
- Note: some wording was edited after the third and last reader test, to answer its items; the Judge read that final text, the reader model did not.

## sources_check
- S1 | confirmed (line 92, reason "Adjacent")
- S2 | confirmed (shapes, 80 N m, 1.74 rad/s, Gazebo damping 10 and friction 5)
- S3 | confirmed (parent-child filter does not apply when the parent is the world body)
- S4 | confirmed (dual problem; friction reference acceleration is pure damping)
- S5 | confirmed (b = 2 / (d_width x timeconst))
- S6 | confirmed (R[1] = R[0]/impratio)
- S7 | confirmed (0.88 rad/s active; 1.48 rad/s in the commented fast settings)
- S8 | confirmed (line 211, the same pair excluded)
- S9 | confirmed: the six searches repeated on GitHub; the two nearest hits (#50, #80) opened, neither reports this contact

## alternatives_tried
- The model's oversized air drag, not the contact, causes the failures | air removed from both versions, seeds 0-19: 10 of 20 succeed as is, 20 of 20 corrected, 0 lost (`runs/judge/evidence/noair.md`, `noair2.md`) | refuted
- Another self-contact of the robot is involved | all robot self-contacts before 2.4 s in seed 2: only this pair, none when corrected (`runs/judge/contacts.py`) | refuted
- The gain is special to the case's ten seeds | seeds 10-19: 4 of 10 as is, 10 of 10 corrected; 3-5 against 10 under four other small changes (`runs/judge/evidence/cloud_10-19.md`) | refuted
- The gain vanishes with the maker's Gazebo joint friction and damping | seeds 10-19: 3 against 7 of 10, 0 lost; seeds 0-9: 5 against 6 (`runs/judge/evidence/cloud_10-19.md`, `cloud.md`) | refuted (smaller, still there)

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | 162 N m of friction, twice the motor limit, acts between two parts that nothing presses together; in five other scenes the joint is locked at 0.0004 rad/s under 80 N m |
| Q2 | yes | corrected, the joint passes the maker's 1.48 rad/s planning speed under full torque, and the maker's own list disables this pair [S1, S7]; the remaining air drag error is in both versions |
| Q3 | yes | the correction changes only this pair; a 1 um clearance gives bit-identical runs to it, and near-zero friction of the pair also frees the joint |
| Q4 | yes | two shapes touching at exactly zero gap, tested because the base is fixed to the world, predict a contact switched by rounding error |
| Q5 | yes | a braked or locked base joint makes simulated arm motion differ from the real arm; the derivation gives the logged torque within 1 % |
| Q6 | no | the maker and MuJoCo Menagerie exclude the pair, robosuite does so for other robots, and no document or issue presents the contact as intended |
| Q7 | yes | all eight alternatives of the case and the Judge's four are refuted by re-run tests |
| Q8 | yes | flips on seeds 10-19, which the case did not use: 6 of 10 failures become successes, 0 lost |

## flips
6 of 10 results change (0 success to failure, 6 failure to success); a harmless change flips 1 of 20: flips

## overall
bug

## deciding_reason
robosuite copied Rethink's collision shapes without the maker's exclusion of this pair, so rounding error switches on a friction brake of up to 162 N m at the base joint. Removing only that pair frees the joint and turns 10 of 11 failed lifts (seeds 0-19) into successes, with none lost.

## open_doubts
How the slowed base joint leads to this particular miss at the hand was not traced joint by joint; the cause rests on the contact being the only difference.
The size of the effect depends on the rest of the arm model: with the maker's Gazebo joint friction and damping the gain is 1 of 10 (seeds 0-9) and 4 of 10 (seeds 10-19). The real joint friction is not published.
A separate model error, too much air drag from oversized finger and link inertias, stays in both versions and is a lead for the Scout.
