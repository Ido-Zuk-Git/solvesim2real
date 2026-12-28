# Ruling open_drawer-R01

## reran
Step 0, my own flip test on seeds 24-35 of both scenes, all seeds run (`runs/judge/q0.sh`, result in `runs/judge/flips/flips.md`): the correction changes 0 of 24 results. The harmless changes were damping 5 % up and down, and a closing pull of 0.73 N (5 % of 14.6 N, `runs/judge/diffs/force_0p73.diff`).
Because of that answer steps 1 to 4 were not completed. Done anyway: seed 14 as is and corrected (`runs/judge/as_is`, `runs/judge/corrected`): state hashes, `numbers.json` and `geometry_corrected.json` identical to the case; `forces_*.json` identical except the run path.
Not re-run: the case's flip tests, variants, hand test, demonstration replays and videos.

## explanation_check
errors found
returned to the Investigator: no
- (not returned: step 0 makes the finding minor, so step 4 was not completed; the defects below were seen on the way)
- algorithm | the section has a listing but no schematic of its own, which formats.md requires
- gap | equation (7) and Figure 5 draw the real closing pull as a constant 14.6 N over 36 mm; that is an assumption joining a peak force [S1] with a travel from another product [S6], and the page does not say so. In S1 Fig. 9(a) the force falls after the break-away, so "26 times" is not a measured ratio
- open | "overstates S somewhat" is too mild: in S1 Fig. 9(a) the median curves of slow and medium drawer openings peak at about 7-8 N, of fast ones at about 19 N (read by eye)
- open | "most of the changed results need the simulator's weak hand" understates it: with the stronger hand the only added failure is seed 2, 311 mm instead of 315 mm against a threshold of 313.5 mm, not a lost grip
- alternatives | of the 3 replays lost with the closing pull, seed 9 misses the threshold by 0.3 mm (313.2 mm); only seeds 4 and 5 stay shut
- map | Figure 1(b): the grey finger pads and the second rectangle of the handle are not named; in Figures 5 and 6 the force F is drawn in the colour of motion

## sources_check
- S1 | confirmed: Table 16 (n 58, 14.6, 5.9, 26.9 N), Table 46 (20.0 and 23.2 N), Figure 12 (2.3 and 4.8 N). It also says faster openings break free at a higher peak
- S2 | confirmed: Fig. 7 right, about 2-20 N, 10 of 14 below about 9 N (by eye); the "around 20N" quotation is there
- S3 | confirmed: 34-39 N break-out, then 0.5-2.0 N over 28 cm
- S4 | confirmed: 25 N +- 5 N, soft close on the last 45 mm
- S5 | confirmed: pull force per drawer 2.4-3.4 kg for 12-22 inch
- S6 | confirmed: 36 mm for slide length 400 mm or above
- S7 | confirmed: damping is "simply a force linear in velocity"; the compiled model shows damping 10, frictionloss 0, stiffness 0
- S8 | partly: my search of the RoboCasa issues and pull requests for "drawer" gives 6, none about opening forces by title; robosuite and the fixture documentation were not searched
- S9 | confirmed: 30-70 N continuous grasping force, 50 mm/s per finger

## alternatives_tried
- a small closing pull already upsets the scene | 0.73 N as a third harmless change, 24 pairs, `runs/judge/flips/flips.md` | refuted: 0 of 24 change
- the lost results belong to one way of gripping, not to drawers in general | seeds of one-finger demonstrations (`evidence/one_finger.json` with `cases/open_drawer/seeds.json`) against flipped seeds | not refuted: all six default-scene flips (2, 4, 5, 8, 11, 14) are one-finger demonstrations; the last third has two, seed 25 opens anyway and seed 32 fails already as is. This limits Q8, not the error in the drawer
- the lost results need the shipped weak hand | per-seed openings of the case's own runs in `runs/hand_all` | not refuted: with coupled fingers at 35 N each, no grip is lost because of the closing pull; one result changes by a 4 mm shorter opening. This limits Q8, not the error in the drawer
- the added force disturbs something else in the episode | largest openings of all flipped runs, `runs/judge/tab.py` on `runs/flips_all` | refuted: in 10 of 11 the drawer stays within 2 mm of closed, in 1 it reaches 19 mm, always inside the 36 mm where the pull acts

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | a closed drawer opens with 0.51 N on average and nothing resists at rest; real drawers start at about 2-39 N [S1-S5] |
| Q2 | yes | a 14.6 N closing pull lies inside the measured and specified range, 0 N does not; it is high for a slow pull |
| Q3 | yes | the demo correction adds only the closing pull; the same finger then reaches 13.7 N, below 14.6 N, and slips off (re-run identical) |
| Q4 | yes | a slide joint with damping only predicts that any force, however small, opens the drawer |
| Q5 | yes | the missing force is plain in the code and the measurements; it lets one-finger grips succeed that a real drawer can defeat |
| Q6 | no | drawer.xml belongs to the simulator's own fixture library, and no note or issue found calls it intended |
| Q7 | yes | nothing else explains the 0.5 N opening: it stays 0.54 N with a stronger hand and needs no special controller |
| Q8 | no | my own test on unseen seeds gives does not flip: 0 of 24 |

## flips
0 of 24 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 72: does not flip

## overall
bug

## deciding_reason
The simulated drawer really lacks any force holding it shut, against every source, but correcting it changed no result on the 24 unseen pairs: the finding is minor, is recorded, and gets no card.

## open_doubts
Steps 1 to 4 were skipped after step 0 answered no; Q1 to Q7 are answered from the case as it stands plus the checks listed above.
The case's own seeds 0-23 do flip (11 of 48), so the effect is not zero: it appears where the hand pulls with one finger, which a third of the benchmark's demonstrations do (33 of 102) but only 2 of the 12 kitchens of my third. A test chosen by grip could come out differently; I did not run one, since choosing seeds after seeing the result would not be a fair test.
Even there, the lost results need the simulator's weak, uncoupled fingers. If the hand is corrected in a later round, the effect of the closing pull should be measured again on top of it.
