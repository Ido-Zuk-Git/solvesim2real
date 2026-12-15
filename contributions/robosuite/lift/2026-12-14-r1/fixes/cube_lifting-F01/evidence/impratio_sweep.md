Choice of GRASP_IMPRATIO (impratio raised only while an object is held), with NoSlip 10 (rejected design v6) for comparison.

## Scene seed 1, key measurement (scripts/keymetric.py: cube rotation relative to the hand)
| setting | 5.7 s -> end ° | hold 8.85 -> 13.85 s ° | cube_height_mm | run |
|---|---|---|---|---|
| as is | 24.541 | 14.646 | 99.74 | pjl/cases/cube_lifting-R01/runs/as_is |
| NoSlip 10 (v6) | 0.317 | 0.272 | 99.82 | pjl/fixes/cube_lifting-F01/runs/v6_s1 |
| impratio 1e3 | 0.666 | 0.362 | 100.00 | pjl/fixes/cube_lifting-F01/runs/v7_1e3_s1 |
| impratio 3e3 (chosen; --base current.diff) | 0.368 | 0.118 | 100.00 | pjl/fixes/cube_lifting-F01/runs/final_s1 |
| impratio 1e4 | 0.603 | 0.059 | 99.94 | pjl/fixes/cube_lifting-F01/runs/v7_1e4_s1 |
| impratio 3e4 | 0.808 | 0.026 | 100.09 | pjl/fixes/cube_lifting-F01/runs/v7_3e4_s1 |
| impratio 1e5 | 2.536 | 0.668 | 100.25 | pjl/fixes/cube_lifting-F01/runs/v7_1e5_s1 |

## Scripted grasp, whole episode with the setting (scripts/probe_impratio.py on the v6 export with its NoSlip off; impratio raised while held), hold 5 s, rotation of the object relative to the grip site
(Robotiq140 rows: the v6 export excludes equality-coupled grippers, so the setting never applies there; see generality for the final fix.)

| config | as is | impratio 1e3 | 3e3 | 1e4 |
|---|---|---|---|---|
| panda_s0 | 22.797 (it 1.02) | 0.142 (it 1.73) | 0.045 (it 1.90) | 0.015 (it 2.73) |
| panda_s1 | 1.134 (it 2.23) | 0.243 (it 1.81) | 0.093 (it 2.63) | 0.118 (it 2.46) |
| panda_s2 | 8.783 (it 1.00) | 0.249 (it 1.24) | 0.092 (it 2.01) | 0.039 (it 2.33) |
| r85_s0 | 3.974 (it 1.00) | 19.975 (it 5.91) | 0.394 (it 1.00) | 0.068 (it 1.00) |
| sawyer_s1 | 5.448 (it 1.96) | 0.719 (it 1.07) | 0.235 (it 1.84) | 0.106 (it 2.91) |
| kin3_s0 | 29.835 (it 1.90) | 8.484 (it 6.63) | 3.357 (it 1.00) | 1.793 (it 1.00) |
| kin3_s5 | 5.376 (it 1.00) | 17.206 (it 7.11) | 0.347 (it 1.00) | 0.129 (it 1.00) |
| ppcan | 0.413 (it 1.22) | 0.121 (it 2.00) | 0.070 (it 2.90) | 0.032 (it 3.60) |

it = mean Newton iterations (solver_niter of the first island) in the hold. Other probes (files runs/impratio/*.json): Panda s0 impratio 1e5 0.297°, 1e6 0.829°; Kinova3 s0 3e4 0.732°, 1e5 0.186°; NoSlip 10: Panda s0 0.346°, Kinova3 s0 0.068°.
