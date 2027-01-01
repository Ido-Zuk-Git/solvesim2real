# Ruling coffee_setup_mug-R01

## reran
First launch: `python3 pjl/reproduce.py <casedir> --out <casedir>/runs/judge/reproduce` ran the whole block. 14 of 18 files were identical (measurements, geometry, frozen-arm test, videos). The four flip tables differed only in the line that counts reused runs; those runs came from the cache, so they are not independent.
Own flip tests with `--fresh` on the last third of the seeds (target 40-59, pretrain 20-29): simulator's own squeeze, 30 N, 70 N, and PR 893 applied (`runs/judge/step0.sh`, `step0.log`). Own logged pair on seed 42 (`own_as_is`, `own_corrected`, `own_key.mp4`).
This launch, after the return: `source_lines.py` re-run, output identical to the evidence; page rendered again in light, dark, phone and with details open. demo.diff, base.diff and the flip evidence did not change, so the flip tests were not repeated.
Results match case.md.

## explanation_check
correct
returned to the Investigator: yes
- all five items of review.md are fixed: both densities of the asset file are stated with their origin, and the refutation no longer rests on the 1000 kg/m3

## sources_check
- S1 | confirmed: 357 g, 8.2 cm x 9.7 cm, wall 0.3 cm
- S2 | confirmed: 0.32 kg, listed under package details, so it can include packaging; height 9 cm
- S3 | confirmed: quotation and Table 9
- S4 | confirmed: 30-70 N
- S5 | confirmed: default density 1000
- S6 | confirmed: no statement on mass, density or weight; no issue about object mass
- density of fired ceramic, 2400 kg/m3 | an estimate, labelled as such; the weighed mugs support the resulting mass

## alternatives_tried
- the flips need the other contact faults of the gripper (weak squeeze, pad friction 2.0, pad torsion) | flip test on a base with 70 N, friction 0.6 and torsional pads (`runs/judge/real_contact_base.diff`, `flips_realcontact2`; friction and torsion values are estimates): 8 of 30 results change (4 success to failure, 4 failure to success); a harmless change flips 2 of 60: flips | refuted
- the correction puts the mass in the wrong place | `runs/judge/com_check.py`: centre of mass of walls and collision pieces agree within 0.8 mm, radii of gyration within 1.5 mm | refuted
- the correction changes something besides the mug's mass | `runs/judge/modeldiff.py`: only mass and inertia of obj_main and quantities derived from them differ | refuted
- the flips exist only at the simulator's weak squeeze | 30 N: 11 of 30 results change (7 success to failure, 4 failure to success); a harmless change flips 4 of 60: flips. 70 N: 5 of 30 results change (2 success to failure, 3 failure to success); a harmless change flips 1 of 60: flips | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The compiled mug weighs 22.6 g; listed real mugs of similar size weigh 320 g (package weight) to 357 g. |
| Q2 | yes | The corrected 327 g lies between the two listed real weights; 22.6 g is 14 to 16 times below them. |
| Q3 | yes | Only mass and inertia of the mug change, and the turn in the hand goes from 5 to 62 degrees; the frozen-arm test shows the same cause without the controller. |
| Q4 | yes | One density of 100 kg/m3 for every object, whatever its material, predicts a ceramic mug that is far too light. |
| Q5 | yes | A policy trained with a 23 g mug learns grasps and motions that the real weight can defeat; results change at 5.8, 30 and 70 N. |
| Q6 | no | It is a default in robocasa's object code, not a setting of this scene; no document, comment or issue gives a reason for it. |
| Q7 | yes | The case's five alternatives and my four are refuted by tests or sources. |
| Q8 | yes | Own test on unused seeds: 24 of 30 results change, against 3 of 60 for a 5 % change of mass. |

## flips
24 of 30 results change (21 success to failure, 3 failure to success); a harmless change flips 3 of 60: flips
with https://github.com/ARISE-Initiative/robosuite/pull/893 applied: 4 of 30 results change (3 success to failure, 1 failure to success); a harmless change flips 2 of 60: unclear

## overall
bug

## deciding_reason
RoboCasa writes 100 kg/m3 onto every object, so a ceramic mug weighs 23 g instead of about 330 g. Correcting only that mass changes 24 of 30 results on seeds the case did not use.

## open_doubts
- With PR 893 applied my own test is unclear: only 9 of 30 episodes succeed there before the correction, so few results are left to change, and no unused seeds remain. The case's own seeds gave 6 of 20: flips.
- At a realistic squeeze the overall success count changes little (30 N: 24 to 21 of 30; 70 N: 25 to 26 of 30), because flips go both ways. The case does not show that a real robot would drop the mug.
- Some failure-to-success flips are light mugs flung upwards in the as-is run; the mechanism was not studied.
- demo.diff is a stand-in in robosuite for the mug only. The cause is in robocasa; a real fix needs a material and a wall volume per object category.
- The density of the ceramic and the friction of a real pad on glaze are not sourced.
