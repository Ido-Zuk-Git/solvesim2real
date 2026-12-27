# Ruling pick_place_can-R01

## reran
Launch 1: seed 28 as is and corrected, videos, and the measurement scripts of `## reproduce` (outputs in runs/judge/evidence): measure.json, sim_delay, rise, real_delay, real_delay_base, lift_timing and real_camera are identical to the case's files. The datasets were not downloaded again, and S10 was used as the case's extracted arrays.
Launch 2: hold.py and simfoot.py on my own logs of seeds 23 and 24 (opening 0.307 and 0.317 s corrected, sideways offset 0.00 mm) match hold.txt. Demo seeds 10-19 run directly with run.py, as is, corrected, and corrected without the finger link: 10 of 10 succeed as is; the same three (11, 12, 19) fail in both corrected versions, as in case.md. A flip.py repeat of the link test on demo 0-19 only returned cached runs and is not counted.
demo.diff changes only the hand's drive (panda_gripper.py, panda_gripper.xml); bug_location is right.

## explanation_check
correct
returned to the Investigator: yes
- none remaining; the five items of review.md are fixed, on the page and in case.md

## sources_check
- S1 | confirmed: 80 mm travel, 50 mm/s per finger, 70 N continuous
- S2 | confirmed: 30-70 N, 80 mm, 50 mm/s per finger
- S3 | confirmed: paper names a Franka Emika Panda; delay and speed reproduced from the case's copy of the data
- S4 | confirmed: as S3; camera lateness uncertain by about one step
- S5 | confirmed: as S3; 6 % of the closings start before 0.10 s, cause not traced
- S6 | confirmed: as S3
- S7 | confirmed: move() and grasp() block; the version used for each recording is unknown, and the page says so
- S8 | confirmed
- S9 | confirmed: 70-100 ms for the Franka Hand, no method given
- S10 | not opened: only the case's extracted arrays were used, not the original file
- S11 | confirmed: mimic joint
- S12 | confirmed: lower latency in 5.10.0, no number
- S13 | confirmed: sensor delay only
- S14 | confirmed: lists the papers of all four datasets, no program version
- S15 | confirmed: links the Deoxys documentation as its robot controller

## alternatives_tried
- the real hand starts within 70-100 ms [S9] and the split into fixed part and waiting time hides it | first visible width change minus travel, no waiting model (runs/judge/realcheck.txt): starts before 0.10 s are 0.7, 0.0, 6.2 and 0.0 % of closings (buds, sailor, sirius, mutex) | refuted for these Panda recordings
- a smaller delay would change nothing | demo 40-59 (runs/judge/push_parts): 0.10 s changes 3 of 20, 0.15 s 6 of 20 | refuted at 0.15 s; weak at 0.10 s
- the finger link causes the failures | demo 20-59 without the link: 14 success to failure, 1 failure to success of 40, the same counts as with it (runs/judge/push_nocouple); demo 10-19 run directly: same seeds fail (runs/judge/direct) | refuted
- the correction adds an unreal opening delay | corrected runs holding the can open after 0.31-0.32 s, real 0.26-0.32 s | refuted
- the flips come from something other than the closing time | fresh seed 29 watched and measured: corrected hand is 37.7 mm up at 0.54 s and never holds the can; 8 of my 10 success-to-failure runs never lift it | refuted; two (demo 49, 55) lift it and lose it

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The hand starts closing after 0.063 s at 136 mm/s and holds the can after 0.264 s; the maker's limit is 100 mm/s for both fingers and logged real hands start after 0.18-0.25 s. |
| Q2 | yes | Corrected start 0.202 s and speed 87 mm/s, against 0.18-0.25 s and 92-93 mm/s in 4274 real closings. |
| Q3 | yes | demo.diff changes only the hand's drive; without the delay almost nothing flips (0 and 1 of 20), and the rise of the hand at closing time predicts 37 of 40 results. |
| Q4 | yes | A command that acts in the same step on a joint allowed 190 mm/s, against a rated 50 mm/s, predicts too early a grasp. |
| Q5 | yes | A policy that learns to lift about 0.3 s after the close command would lift before a real Panda's hand holds the can; the page's sources and numbers hold. |
| Q6 | no | It is in the gripper model shared by every task with this hand; no documentation calls it intended. |
| Q7 | yes | Laboratory software, late width log, sensitivity to any change, slow fingers alone, the finger link and a shorter real delay were each tested and do not explain it for the Panda. |
| Q8 | yes | Own test on unused seeds: 6 of 20 (demo 40-59) and 5 of 10 (fresh 20-29) change, harmless changes 0 of 60. |

## flips
6 of 20 results change (5 success to failure, 1 failure to success); a harmless change flips 0 of 40: flips
Demo seeds 40-59. Fresh seeds 20-29: 5 of 10 results change (5 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips

## overall
bug

## deciding_reason
Four sets of real Panda recordings and the maker's speed limit put the closing at about 0.5 s against 0.26 s in the simulator, and putting in only that delay and speed changes results on seeds the case never used, where harmless changes do not.

## open_doubts
- The size of the effect depends on the delay: at 0.10 s (the value of S9, newer arm, no method) only 1 of 20 and 3 of 20 results change. The finding is for the Panda with the system software of these recordings.
- The program version behind each recording is unknown; the split of the start time into the hand's part and waiting rests partly on the published version.
- Camera check: from paired differences the width log could be about 0.02 s late, not 0.01 s as the page gets from separate medians; this does not change the ruling.
- The finger link (P3) does not affect success; the Corrector may treat it separately. The delay must be given in seconds and cleared at a reset.
- Early starts in the Sirius set and the three grasps that succeed above H are not traced.
