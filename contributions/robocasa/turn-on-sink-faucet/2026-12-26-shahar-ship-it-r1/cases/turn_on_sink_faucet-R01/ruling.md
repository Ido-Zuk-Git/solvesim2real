# Ruling turn_on_sink_faucet-R01

## reran
- Seed 12 as is and corrected (`$RUN`), then lever.py, coast.py, geom.py, bench.py, all_sinks.py and page_numbers.py called from `evidence/` exactly as in `## reproduce`, with outputs in runs/judge/evidence2: all run, and all outputs are byte-identical to `evidence/` (lever.json was not compared byte for byte, it contains run paths; its time series lever.csv is identical).
- First launch: sag seed 0 (0.1247 rad soft, 0.00012 rad with demo.diff), the time-step test (six runs) and the videos were re-made; the numbers match, the videos were not compared frame by frame.
- Compared the compiled models as is and corrected: only the two lever hinges (armature, damping, frictionloss, firmness of the friction) and quantities derived from them differ, so demo.diff changes only the bug.
- Own flip test on the last third of both seed sets (28 pairs, planned before running): line under `## flips`.
- Not re-run by me: the case's own two flip tests and the `settle` and `parts` pushes. The Investigator re-ran the whole block after the return (runs/ret_block.txt, exit 0), with the same flip lines.

## explanation_check
correct
returned to the Investigator: yes
- All eight items of review.md are fixed: Figure 5 now shows one rigid shaft with a brake held by the faucet body; labels in Figures 3 and 5 are clear; the 1.3 to 1.7 N m has its time span (12.9 to 14.0 s, checked: 1.31 to 1.67); the mean torque has its own symbol; the tolerance limit 0.125 N m is on the map and in the table; the reproduce block uses `$PY` and the renamed page_numbers.py.
- Rendered again in light, dark, phone and with open details: no overflow, console error or missing file. The reader test was run once more and every item is answered; the sentences changed after it are listed in response.md and were read here, not by the reader.

## sources_check
- S1 | confirmed: open-close 0.25 to 0.4 N m, turn 0.15 to 0.40 N m
- S2 | confirmed: rotation 0.25, open 0.20 N m, each +0.1/-0.075; its wear curve stays at 0.2 to 0.3 N m over 350 000 cycles
- S3 | confirmed: armature is an added inertia, usually from a geared rotor; helps stability "even for small values"
- S4 | confirmed: no mention of armature, friction or damping
- S5 | confirmed: no mention of armature, friction or damping
- S6 | confirmed: no issue or pull request found about the lever's values

## alternatives_tried
- The flips come from the firmer friction setting that the correction adds, not from the wrong values | original values plus the firm setting alone, on the four flipped seeds (runs/judge/which/pushes.md) | refuted: 0 of 4 change; inertia alone changes 3 of 4, friction alone 4 of 4
- The unsourced damping carries the result | damping left at 0.5, inertia and friction corrected, same four seeds (runs/judge/which/pushes.md) | refuted: 4 of 4 still change to success
- The damping (P3) does not matter and should not be a kept part | damping alone set to 0.05 (runs/judge/which_damping, runs/judge/damping12) | refuted: it changes 1 of the 4 flipped seeds, and 1 of seeds 12 and 17
- The flip is an error added by the correction | seed 44 logged on both sides (runs/judge/evidence/lever44.json, s44.mp4) | refuted: as is the lever reaches only 0.053 rad with up to 1.25 N m from the hand; corrected it passes 0.40 rad with at most 0.49 N m
- Worn or other real cartridges need about 1 N m | wear curve in S2 and a web search | refuted as far as searched: no operating torque near 1 N m found; the 12 to 13 N m on other sheets is for the mounting nut

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | 1.3 to 1.7 N m only makes the lever creep, and it coasts 0.274 s with nothing touching it; a real lever needs at most 0.40 N m and stops within 0.0041 s |
| Q2 | yes | the corrected friction lies inside the data sheets' range, the inertia near that of a steel lever, and the lever opens with at most 0.48 N m |
| Q3 | yes | only the lever's hinge values change, and the stored values alone predict 0.266 s of the measured 0.274 s of coasting |
| Q4 | yes | armature 2 kg m2 on a 33 g lever, and 1 N m of friction, predict a sluggish lever that coasts |
| Q5 | yes | same values in all 50 sink models; the hand must push several times harder than on a real faucet, shown without the robot too |
| Q6 | no | no documentation or paper gives a reason, and MuJoCo documents armature for geared rotors, which a faucet lacks |
| Q7 | yes | controller, time step, water pressure, damping, the firm friction setting and worn cartridges were each tested or checked and refuted |
| Q8 | yes | own test on fresh seeds: flips, 4 of 28 against 0 of 56 harmless |

## flips
4 of 28 results change (0 success to failure, 4 failure to success); a harmless change flips 0 of 56: flips

## overall
bug

## deciding_reason
The lever's hinge carries over 500 times the inertia of a heavy real lever and 2.5 times the highest data-sheet friction. Correcting only these values turned every as-is failure among the 28 fresh runs into a success (p = 0.011).

## open_doubts
- The real damping is unpublished; 0.05 N m s/rad is an estimate, and it can decide single runs. The fix must settle it.
- The friction range rests on two cartridge data sheets, and the real lever's mass is an estimate (a deliberately heavy one).
- One of the case's 56 pairs (seed 0) turns from success to failure because the light lever is knocked aside; none of the 28 fresh pairs does.
- The demo correction sits in robosuite only because the scene can change nothing else; the real fix belongs in RoboCasa's sink models.
