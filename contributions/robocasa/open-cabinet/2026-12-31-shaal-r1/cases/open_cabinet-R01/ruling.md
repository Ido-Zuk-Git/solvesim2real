# Ruling open_cabinet-R01

## reran
`python3 pjl/reproduce.py` on the whole block (output in `runs/judge/reproduce`): it ran to the end. 15 of 24 files are identical; the nine flip tables differ only in the line that counts reused runs. Its flip tables use kept runs, so they are not an independent repeat; my own flip tests below are fresh.
The numbers of `case.md` and of the page were recomputed from the logs and evidence files and match.
`demo.diff` was read: it changes only the cabinet's hinged doors (weight, damping, friction, closing torque, contact with their own carcass). `## bug_location` is correct at every line.

## explanation_check
correct
returned to the Investigator: no

## sources_check
- S1 | confirmed: both quotations; the force curve was digitised again from a fresh download, with the identical result
- S2 | confirmed: 35°; the version without automatic closing is "For handle-less applications"
- S3 | confirmed: dead point at an opening angle of about 20°
- S4 | confirmed: 16 mm 11.6 kg/m², 18 mm 13.1 kg/m²
- S5 | confirmed: the sentence on binding
- S6 | confirmed: parent and child bodies are exempt from contact unless the parent is the world body
- S7 | confirmed by my own searches for "hinge" and "cabinet door": no issue or pull request on cabinet hinge springs
- S8 | confirmed: 30-70 N

## alternatives_tried
- the flips come from the estimated damping (0.3 instead of 2 N m s/rad) | the demo with the old damping 2, target 32-47 and pretrain 20-29 (runs/judge/parts.txt): 3 of 26 change (target 37, 38, 41) against 2 with the demo; the closing itself follows from the spring | refuted
- the flips come from the door wedged against a neighbouring fixture | clearance to neighbours added, both of my seed sets (parts.txt, parts_ext.txt): the same 2 of 26 and the same 9 of 52 change | refuted
- the flips come from the weak simulated grip | 70 N grip with real finger friction as the base, the 52 extension seeds (grip70_ext.txt): 8 of 52 results change, a harmless change flips 0 of 104: flips | refuted
- a flip comes from an error of the correction, not from the bug | target 37 logged (run_door_s37.json): as is the door sits untouched for 4.35 s at 14.7 to 12.5 degrees and is taken again; corrected it is released at 28.6 degrees moving shut and closes; without the spring this seed does not flip | refuted
- one part carries everything | P1 and P2 without the weight change 4 of 26 and 3 of 52; P2 and P3 without the spring 1 of 26 and 7 of 52; P2 alone 1 of 26 (target 41, which also flips under both harmless changes) | refuted for P1 and P3; P2 alone changes no result beyond that, but the weight cannot be corrected without it

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | A door left at 8.7 degrees is still at 8.0 degrees 3.8 s later, and it needs 9.2 N m at 20 degrees; the measured real door closes from there and needs about 1.5 N m. |
| Q2 | yes | The corrected door follows the measured opening force, weighs 6.3 kg as fibreboard does, and shuts itself from below about 23 degrees; the torque agreement is a fit, the closing is not. |
| Q3 | yes | The demo changes only the door's hinge, clearance and weight; the door alone, without a robot, stays as is and shuts when corrected. |
| Q4 | yes | A joint with damping only cannot close a resting door, and the pivot's geometry alone predicts the 1.89 mm overlap. |
| Q5 | yes | A policy trained here learns to let go of an ajar door and come back to it, and to pull a door of 0.2 kg; sources and derivation hold. |
| Q6 | no | Not documented; the same authors give every oven, fridge, dishwasher and microwave a spring and friction. It is in the simulator's cabinet model, not in this scene. |
| Q7 | yes | The case's seven alternatives and five of my own are refuted by tests. |
| Q8 | yes | My first 26 seeds were unclear; the one allowed extension, fixed before it was run, gives flips, and so do all 78 pooled. |

## flips
2 of 26 results change (2 success to failure, 0 failure to success); a harmless change flips 3 of 52: unclear
9 of 52 results change (8 success to failure, 1 failure to success); a harmless change flips 3 of 104: flips
The first line is the Judge's third (target 32-47, pretrain 20-29). The second is the one extension: the next 52 published demonstrations, picked by the Uplift's own rule, with the seeds and the decision rule written down before any run.
All Judge seeds pooled, by the rule of `flip.py`: 11 of 78 against 6 of 156, p = 0.006: flips.

## overall
bug

## deciding_reason
Without a robot the simulated door never closes and scrapes hardest where a measured real door is almost free; correcting it changes 11 of 78 results on seeds the case never used, against 6 of 156 for a harmless change.

## open_doubts
- The first Q8 test was unclear, and only the extension settles it. The extension's inputs are not among the scene's seeds; they are in `runs/judge/ext_case`.
- Which part decides varies by seed: in the extension 7 of 52 change without the spring. The missing spring, first in the claim, is not the main cause of the flips there; the whole door is.
- The spring's strength rests on one measured cabinet and an estimated lever arm of 0.4 m; the damping of 0.3 N m s/rad is an estimate.
- The replayed hand does not react to a door that has shut: a flip shows that the recorded motion no longer fits, not that a reacting robot would fail.
