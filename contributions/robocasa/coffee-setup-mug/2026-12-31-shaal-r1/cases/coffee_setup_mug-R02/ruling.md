# Ruling coffee_setup_mug-R02

## reran
`python3 pjl/reproduce.py` on the whole case: every evidence file the same as the case's; the four flip tables differ only in the line that counts cached runs (their runs came from the cache, so they are not an independent repeat).
Independent: `pjl/flip.py --fresh` on my own seeds (runs/judge/q1.sh, q2.sh), see `## flips`; two flipped seeds logged and watched. demo.diff changes only the two finger motors and the finger damping.
Each part alone, target 0-9: P2 alone (kp 10000, limit 20 N) changes 4 of 10 results; P1 alone (limit 30 N, kp 1000) changes 0 of 10, because the weak spring never reaches the limit on a handle. P1 matters once P2 is corrected (12 of 30 with PR 893 applied). Both are kept; the Corrector must not send P1 without P2.

## explanation_check
correct
returned to the Investigator: no
- minor: see | the caption of Figure 3 says that the right mug "stays level" (Figures 1 and 7 also say "level"); in the log it tilts 11 to 17 degrees together with the hand | "stays nearly upright; it turns only 4° in the hand"
- minor: fix | in equation (7) k′ and L′ are upright, elsewhere they are italic | italic
- minor: physics | Table 1 quotes [S2] "cannot apply forces below 30 N" under "Independent measurement", but the paper takes that minimum from the manual [S1]; only the 31.15 N and 33.94 N are its own measurements | say so

## sources_check
- S1 | confirmed: "Grasping (continuous) force adjustable [N] 30-70", "Travel Speed (per finger) [mm/s] 50"; it does not say whether the force is per finger or the sum
- S2 | confirmed: Table V, 32 N -> 31.15 +- 0.55 N, 35 N -> 33.94 +- 0.68 N, force gauge at the fingertip; its 30 N minimum cites the manual, so it is not independent
- S3 | confirmed: gripper_control sends grasp_msg.force = 30.0, with tolerances of 0.08 m, so the grasp counts as successful and the force is held
- S4 | confirmed: force in N is an argument of grasp; the example uses 60
- S5 | confirmed: open, kp 10000, damping 410, "with the same 20 N force limit"
- S6 | confirmed: droid sends goto(force=0.1); the fairo client calls move(width, speed) without the grasp flag (fairo file read from the Investigator's copy, my download failed)
- S7 | confirmed: both reports; 25 N is below the hand's range and was sent with default tolerances

## alternatives_tried
- the pads' missing resistance to twisting lets the mug swing, not the weak squeeze | frozen-arm test with torsional friction (5 mm patch) on the pads (runs/judge/frozen_alt.py): own spring 88 degrees after 1 s, 30 N 4.7 degrees | refuted
- the friction arm of 5.7 mm, read in the corrected run, does not hold for the run as is | as is, when the mug hangs: 5.6 mm, 0.10 N m available against 0.12 N m needed; corrected 0.58 to 0.68 against 0.20 N m (runs/judge/asis_margin.py) | refuted
- the results flip through something other than the squeeze | target 43 logged: 4.4 N and a turn of 71 degrees as is, 30 N and 14 degrees corrected, failure to success (runs/judge/re/grip43.json) | refuted
- the correction spoils results through an error of its own | target 42 logged: held with 30 N, the mug hits the machine with 24 N and is torn out; with 5 N it gives way. A consequence of a firm grip on a recorded path | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The hand holds the handle with 5.8 N; the real hand's lowest setting is 30 N, and the mug turns 58 degrees in the hand. |
| Q2 | yes | The corrected squeeze is 28.5 to 30 N, the low end of the real 30-70 N [S1] and the force a published control program sends [S3]. |
| Q3 | yes | Only the finger motors and their damping change; with the arm frozen, the squeeze alone decides whether the mug turns. |
| Q4 | yes | A spring of 1000 N/m cut at 20 N gives about 0.5 N per mm of width and never reaches 30 N, by reading two lines. |
| Q5 | yes | A policy trained here learns that thin objects slip from a hand that in reality grips them 5 times harder; the argument holds at each step. |
| Q6 | no | No document or comment gives a reason; the values are the simulator's own, the same as those of another maker's gripper. |
| Q7 | yes | The case's seven alternatives and my four are refuted by tests; the sum-of-both-fingers reading still leaves the squeeze 2.6 times too low. |
| Q8 | yes | My first test was unclear (8 of 30 against 8 of 60); the one allowed extension on 60 unused episodes flips (21 of 60 against 17 of 120), and so do all 90 together. |

## flips
all 90 of the Judge's own pairs: 29 of 90 results change (5 success to failure, 24 failure to success); a harmless change flips 25 of 180: flips
first test, target 40-59 and pretrain 20-29: 8 of 30 results change (2 success to failure, 6 failure to success); a harmless change flips 8 of 60: unclear
extension, 60 new episodes: 21 of 60 results change (3 success to failure, 18 failure to success); a harmless change flips 17 of 120: flips
with https://github.com/ARISE-Initiative/robosuite/pull/893 applied, only the limit 20 -> 30 N, on the first 30: 12 of 30 results change (1 success to failure, 11 failure to success); a harmless change flips 8 of 60: flips

## overall
bug

## deciding_reason
The finger motor is a weak spring cut at 20 N, so the hand holds a mug handle with 5.8 N where the real hand gives at least 30 N. Correcting only that changes 29 of 90 results on episodes the case did not use, against 25 of 180 for a 5 % change.

## open_doubts
- Q8 was decided by an extension. The first 30 seeds alone were unclear, and the scene had no other unused seeds: round 01 had tried stronger grips on the first third. I made 60 episodes from RoboCasa demonstrations that no seed uses, chosen from their first states only, with an unchanged copy of the scene. Selection, size and decision rule were written down before the runs (runs/judge/notes.md).
- The effect is moderate in this scene: about 1 result in 3 changes, and about 1 in 7 changes at a 5 % touch.
- No source says in words whether 30-70 N is per finger or the sum. The fingertip gauge [S2] supports per finger. If it is the sum, the lowest setting is 15 N per pad, and this mug would slip at it too.
- The manual's range holds for a grasp command. What a hand holds with after a plain move command, as DROID sends, is not documented.
- The friction of a real pad on glazed ceramic is not known; the simulator's 2.0 was kept.
- PR 893 corrects P2 if it is merged; then only the 20 N limit (P1) is left to send.
