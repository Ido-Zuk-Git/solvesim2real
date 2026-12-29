# Ruling plugin-R01

## reran
- Flip test of my own, --fresh, on seeds and variant layouts that the case did not use (runs/judge/queue3.sh, runs/judge/flips/): 14 of 14 pairs change, 0 of 28 harmless. The case's own seeds gave 10 of 10 and 0 of 20: same picture.
- Each part alone, seeds 4, 9, 12 (runs/judge/parts/): stiffness alone fails 3 of 3; damping alone succeeds 3 of 3.
- Key pair, seed 2, as is and with demo.diff (runs/judge/as_is, corrected): state hashes equal to the case's runs (as is succeeds, corrected fails); page_data.json made again from them is identical, and tracking.json has the same content under other run paths.
- Page numbers recomputed from the logs (runs/judge/check_nums.py): 0.04 and 9.26 mm at touch, 6.388 and 6.240 s, largest error of joint 2 0.022 and 0.040 rad: match.
- Gains read again from both ARX binaries, evidence/recorded_motions.txt and evidence/cartesian_ramp.md made again: identical.
- Not re-run: the case's own flip tables (flips.md, variants*.md); my own tests stand in for them. Of the runs added for the return, the commands, diffs (sha256) and raw run.json were checked, not re-run.

## explanation_check
errors found
returned to the Investigator: yes
- gap, step 6 (and roadmap box 4): says that the miss comes about because "the push begins while the arm is still swinging". In the log the plug strikes at 6.24 s, still in the fast descent (about 90 mm in 0.3 s, goal moving); the push starts at 6.32 s. Right: about 2 mm of swing is left when the descent starts, and in the descent joints 2 to 4 fall up to 0.036-0.039 rad behind and overshoot (runs/judge/touch_timing.txt). Also, the swing time does not decide the result: 4400 with ARX's damping has the same 0.53 s of eq. (4), and the plug goes in 3 of 3 (runs/judge/parts.txt). What decides is the size of the error, which the stiffness sets (eq. 3). The cause, the gains, stays the same, and the claim rests on the runs.
- minor: roadmap | box 1 says "the same commands"; the controller reacts to the measured positions, so the commands differ a little | "the same controller"
- minor: (top) | the lede has four sentences, the limit is three | move the sentence about the ramp to section 3
- minor: see | the reader test was run before the last wording fixes, not on the final page | run it once more after the Corrector's edits
All eight items of review.md are done. Rendered light, dark, phone and open: no overflow, no missing image, figures legible.

## sources_check
- S1 | confirmed: gains and clamps read again from the binary; unit for joints 1-3 is inferred, and the page says so
- S2 | confirmed: config.h and arx_can.h downloaded again
- S3 | confirmed: downloaded again; Kp 0 to 500; it is the motor of joints 4-6 only
- S4 | confirmed: gains read again from the binary
- S5 | confirmed: frictionloss 0.3
- S6 | confirmed: x5.py lines 42 and 43, eval_env.py process_control_info; no reason or source for the gains
- S7 | not opened again: the slot and prong widths are the case's; the result does not rest on them, since the runs decide
- S8 | confirmed: quotes found; no gains given

## alternatives_tried
- the failure comes from the benchmark's ramp, which restarts from the measured angle at every command | ramp from the last command, seeds 4, 9, 12 (runs/judge/ramp.txt): ARX's gains fail 3 of 3, the shipped gains succeed 3 of 3 | refuted
- a target speed, as ARX's controller sends it, removes the lag | the same ramp with its slope as target speed (runs/judge/ramp.txt): ARX's gains fail 3 of 3, the shipped gains succeed 3 of 3 | refuted
- joint friction, which the model lacks, would calm the arm on a realistic ramp (the case tried it only on the benchmark's ramp) | 0.3 N m on every joint, ramp from the last command with target speed, seeds 4, 9, 12 (runs/judge/fric_ramp.txt): 3 of 3 fail | refuted
- the other published controller's softer joint-mode gains would succeed on a realistic ramp | arx5-sdk joint gains, ramp from the last command with target speed, seeds 4, 9, 12 (runs/judge/sdkj_ramp.txt): 3 of 3 fail | refuted
- only one of the two gains matters | each alone, seeds 4, 9, 12 (runs/judge/parts.txt): stiffness alone fails 3 of 3, damping alone 0 of 3 | the stiffness decides; see deciding_reason
- the result flips after any small change | stiffness and damping together 5 % up and 5 % down: 0 of 28 (runs/judge/flips.txt) | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The simulated arm follows with 4400 N m/rad, 29 times what ARX's library sends and 8.8 times what the motor command can carry; joint 2 stays within 0.001 rad in the last second |
| Q2 | yes | The correction uses the gains read from the maker's own library (S1, S4), and the open arx5-sdk uses values of the same size (S2) |
| Q3 | yes | demo.diff changes only the two gains of the arm; with them 14 of 14 of my pairs fail, and the logged joint error grows from 0.001 to 0.036 rad |
| Q4 | yes | A position servo this stiff has almost no lag, so read alone it predicts precise insertions that a softer real arm would miss |
| Q5 | yes | Lag and overshoot of a softer arm against a slot with 0.23 to 0.50 mm of play is convincing, and holds on a ramp like ARX's; the page's error in step 6 is about when the miss arises, and the claim rests on the runs |
| Q6 | no | The values are in the robot description used by every X5 task, without a reason or source; the paper names controller dynamics only as a general gap |
| Q7 | yes | Ramp, target speed, friction on both ramps, fragility and documentation are refuted by runs or reading |
| Q8 | yes | flips in my own test on unused seeds and variant layouts |

## flips
14 of 14 results change (14 success to failure, 0 failure to success); a harmless change flips 0 of 28: flips

## overall
bug

## deciding_reason
With the maker's gains, on seeds the case never used, every success becomes a failure, while 5 % changes flip nothing; this holds with friction and with a ramp and target speed like those of ARX's controller.
The stiffness (P1) decides the result. The damping (P2) is real but changes no result alone (0 of 3), and P1 fails with or without it. P1 with the shipped damping gives a much slower arm that ends 0.2 to 0.6 m from the outlet, not the 9 mm miss, so the two gains should be corrected together.

## open_doubts
- The gains of RoboDojo's own real arms are not published. With 500 and 5 on every joint 4 of 5 layouts succeed (the case's runs), so the finding holds for the gains that the two published controllers use, not for every setting the motor allows.
- The arx5-sdk's joint-mode gains fail on 7 of 10 layouts, not all, on the benchmark's ramp (the case's runs); on the ramp from the last command they fail 3 of 3 (mine).
- A slower or more patient controller was not run; it could succeed with the maker's gains.
- The cause is in RoboDojo's robot description (a companion repository), not in Isaac Lab; the demo correction in Isaac Lab is a stand-in. The fix belongs in x5.py.
- The unit N m/rad of ARX's gains for joints 1 to 3 is inferred, not documented.
