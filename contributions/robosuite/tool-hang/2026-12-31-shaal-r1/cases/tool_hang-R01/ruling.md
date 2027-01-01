# Ruling tool_hang-R01

## reran
- Seed 17 as is and corrected: same state hashes as the case. `press_test.csv` and `demo_depth.txt`: byte-identical. `stiffness.py` on seeds 17, 36 (as is) and 3 (corrected): same lines.
- My own flip tests: `runs/judge/flips.sh` (last third, `--fresh`) and `runs/judge/flips2.sh` (new seeds 45 to 74).
- Not re-run, because Q8 is not yes (judge.md, step 0): the case's flip tests, its videos, `jam_normals`, `contact_audit`, `check_dt`, `check_hollow`.

## explanation_check
errors found
returned to the Investigator: no
- see (Figure 4 and the text under it), case.md ## why_problem: "only the weights, the contacts and the tip's shape differ" is wrong. The test also holds the frame's angle with a spring proportional to the frame's own inertia, so the light frame is held 7 to 12 times more weakly. With the corrected model's hold for both, 2 N moves neither tip off the rim; 5 N moves only the as-is one. With the as-is hold for both, both are lost from 5 N.
- gap (step 5): eq. (5) gives 2 / 36.1 = 0.055 mm at 2 N, less than the 0.10 mm overlap, so it predicts that the tip stays; Figure 4 shows it lost. The page does not notice this; the cause is the weaker hold.
- title, lede, roadmap step 5, fix: that the correction changes task results is not established (## flips). "30 further attempts ... will decide" (open): they did not.
- map (Figure 1a): the lean is labelled 12.3 degrees but drawn as 4.75 degrees; the side view shows only part of a lean that is mostly out of the page. The caption must say so.
- fix: the page does not say that the correction takes the wrench from 178 g to 141 g, away from the 187 g of the real one [S7 of case.md].
- open: "The real rod's weight and material are not published": the product page linked in S6 gives alloy steel and an item weight of 2.77 lb (1.26 kg, sold as a 2-pack).

## sources_check
- S1 | confirmed: depth at rest and the two-time-step minimum
- S2 | confirmed: contacts are soft by design
- S3 | confirmed: steel 7850, rolled brass 8430 to 8730, osmium 22610 kg/m3
- S4 | confirmed: 200 GPa; brass 102 to 125 GPa
- S5 | confirmed: 30-70 N
- S6 | confirmed for the text, but it links the exact stand (https://www.amazon.com/dp/B07QF7WZXH): alloy steel, 2.77 lb, which the case calls unpublished
- S7 | confirmed: 187.00 g, Cr-V steel

## alternatives_tried
- the press test's difference comes from how the frame is held, not from the contact | same absolute holding stiffness for both models, `runs/judge/press_same_hold.py` | true at 2 N; refuted at 5 N with the stiffer hold (as is lost 4 of 4, corrected 0 of 4); with the weaker hold both are lost from 5 N
- one part does all the work | each part alone and left out, `runs/judge/press_parts.txt` | not refuted for P2: the frame's weight alone holds the tip at 2 and 5 N. P1 adds stiffness and holds at 5 N only with the stiffer hold. P4 changes nothing in this test. P5 alone does not hold the tip; leaving it out changes nothing up to 10 N
- the new failures come from the rod's insertion, as the claim implies | state at the end of my 18 success-to-failure flips | not supported: 11 of 18 end with the frame assembled and fail at the wrench

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | the rod sinks a median 1.54 mm into a 1 mm wall in 60 published demonstrations; contact stiffness measured at 36.1 N/mm, steel about 32000 N/mm (estimate) |
| Q2 | yes | 4193 N/mm and a 137 g frame are closer to steel, and the real stand is sold as alloy steel; the wrench's total mass (141 g) moves away from the real 187 g |
| Q3 | yes | measured stiffness follows the formula in both models, and with the same hold 5 N sinks the tip past the rim only as is; the 2 N result of the case is an artefact of its test |
| Q4 | yes | a 500 kg/m3 metal and a 0.02 s contact time predict 0.14 mm of sinking under 5 N |
| Q5 | yes | parts that pass through thin walls are a plausible gap for contact-rich insertion; this covers the sinking only, not the claim that many attempts fail |
| Q6 | no | neither value is among the simplifications listed in the docstring of _load_model; MuJoCo leaves both to the user |
| Q7 | yes | for the sinking: it also occurs under human control, and with equal holding stiffness at 5 N; not for the claimed effect on results, which Q8 covers |
| Q8 | unclear | 6 of 30 against 5 of 60 on the last third, 18 of 60 against 30 of 120 on new seeds; together 24 of 90 against 35 of 180, p = 0.12 |

## flips
6 of 30 results change (5 success to failure, 1 failure to success); a harmless change flips 5 of 60: unclear
added once, new seeds 45 to 74 of both variants: 18 of 60 results change (13 success to failure, 5 failure to success); a harmless change flips 30 of 120: unclear

## overall
bug

## deciding_reason
The frame's weight and the contact softness are wrong and make the rod sink through a wall it should rest on. On 90 pairs that the case did not use, correcting them does not change clearly more results than a harmless 5 % change, so the finding is minor: recorded, no card.

## open_doubts
- An effect on results is not excluded. Seen afterwards and not planned: 48 of 90 succeed corrected, 60 as is, 59 and 64 with the harmless changes. The case's tests at 70 N grip and with two changed controllers did flip; I did not repeat them, and they do not overrule my test.
- How stiffly the real hand holds the frame's angle decides whether the tip stays on the rim; neither the case nor I measured it.
- P4 needs the real wrench's mass before it is used; P5 is a repair that the stiff contacts need, not a shown cause.
- I did not watch a video of a flipped seed, and did not test success counts part by part.
