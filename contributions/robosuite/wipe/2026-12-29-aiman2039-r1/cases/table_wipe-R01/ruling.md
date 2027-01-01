# Ruling table_wipe-R01

## reran
First launch: `flip.py --fresh` on last-third seeds (`runs/judge/flips`, `flips_pr878`), coefficients 0.12, 0.21, 0.39, 0.6 and three other paces on the same seeds, press control, and `reproduce.py` on the case as it stood then. All matched case.md; four flips files differ only in the line counting kept runs, and the flip runs inside `reproduce.py` came from the cache.
After the return: the three faster programs again with `--fresh` on last-third seeds: 0 of 30 lost at 0.6, 8 at 0.7, 19 at 0.8, 28 at 0.95 (case, other seeds: 0, 12, 17, 26). Three of the 20 stick/creep runs: identical rows. Every cell of threshold.md recounted from its raw run files: agrees.
Not re-run: the light-press sweep and the other 17 stick/creep runs.

## explanation_check
correct
returned to the Investigator: yes
All six items of review.md are answered. The page was rendered again after the last edit; the reader test ran just before the last wording fixes, and every item has an answer.

## sources_check
- S1 | confirmed: 5.61 N / 5.91 N = 0.95 from Figure A4(c); the zero of the estimate "shifts by a few newtons"; Table 3 is a language model choosing tools. The page now says all of this
- S2 | confirmed in the clone: whiteboard and whiteboard eraser
- S3 | confirmed: friction 0.1 to 1.0; 8 of 10 real trials without direct force sensing
- S4 | confirmed: element-wise maximum at equal priority
- S5 | not confirmed: the file returns 404; 0.39 is known only from a search excerpt, and the page says so
- S6 | confirmed: ice on steel 0.03, PTFE on PTFE 0.04
- S7 | confirmed: felt on steel 0.22 dry
- S8 | confirmed: still open; its changed lines equal the diff used
- S9 | confirmed: "between 0.06 0.12" for porcelain, stated without a test
- S10 | confirmed: "Friction testing determined: 0.21"; surfaces and method not stated

## alternatives_tried
- the flips need the exact value 0.95 | scene's program on last-third seeds: 0.06 flips 0 of 20, 0.12 4 of 20, 0.21 9 of 20 (harmless 0 of 40: flips), 0.39 13 of 20, 0.6 18 of 20 (runs/judge/ret_mu006_scene, push_mu, flips_mu021) | refuted from 0.21 up; weak at 0.12; not refuted at 0.06
- only this scene's program fails | three faster programs, last-third seeds: 0 of 30 at 0.6, 8 at 0.7, 19 at 0.8, 28 at 0.95 (runs/judge/ret_push_pace) | refuted near 0.95; at 0.6 and below only the scene's slower program loses runs
- another open pull request already changes this friction or the contact rule | diffs of 867, 878 and 888 read; pad and table files searched for a priority setting | refuted
- the failure comes from something other than friction | seed 18 watched and logged: friction/press 0.95 while creeping at 1 to 8 mm/s; seed 2 sticks at 0.61, below its limit | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | An eraser on a whiteboard slides with friction/press 0.03, the tabulated value of ice on steel; every eraser value found is at least twice that |
| Q2 | yes | 0.95 is the only value found that was taken from a robot wiping a real whiteboard; its error is large (0.44 to 1.46 for 3 N), but 0.03 lies far outside it |
| Q3 | yes | The demo changes one number, the logged contacts carry it, and the pad then sticks or creeps for lack of push against friction |
| Q4 | yes | A whiteboard with a sliding coefficient of 0.03 looks wrong from the code alone |
| Q5 | yes | A program trained at 0.03 never learns to overcome or limit friction; S3 trained with 0.1 to 1.0 for a real whiteboard |
| Q6 | no | The documentation calls it a whiteboard and an eraser and gives no reason for 0.03; it is the default the benchmark runs |
| Q7 | yes | No other cause of the low friction or of the failures survives; how many programs fail depends on the real coefficient, which the page states |
| Q8 | yes | flips in my own fresh test on unused seeds, and still flips at 0.21 |

## flips
19 of 20 results change (19 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips
with https://github.com/ARISE-Initiative/robosuite/pull/878 applied: 15 of 20 results change (15 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips

## overall
bug

## deciding_reason
The simulated whiteboard is as slippery as ice on steel, against 0.95 estimated on a real one; changing that one number turns 19 of 20 unused runs from success to failure, and 0.21 still turns 9 of 20.

## open_doubts
- The real coefficient is poorly known: 0.95 is one stroke at 5.9 N from joint torques with a zero error of a few newtons; the other values (0.06 to 0.39) have unknown conditions or no test. The Corrector must settle a value or range and not take 0.95 as measured.
- The size of the effect depends on it. At 0.6 and below only the scene's own slow program loses runs, and at 0.06, the lowest stated value, it loses none of 20. A program that controls its press succeeds at 0.95.
- The simulated press (13 N sliding, 47 N stuck) is above the 5.9 N at which 0.95 was estimated.
