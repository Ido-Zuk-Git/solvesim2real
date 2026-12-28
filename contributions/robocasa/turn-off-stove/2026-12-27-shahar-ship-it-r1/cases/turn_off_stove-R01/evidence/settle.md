# Settling the correction: the Scout's third (target 0-19, pretrain 0-9), as is against each version

`python3 pjl/flip.py --push ...` with evidence/variants/*.diff and demo.diff (= mu0.8_arm). Harmless-change flips on the same seeds: 1 of 40 (Scout).

## settle (target 0-9)
as is: 7 of 10 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| mu0.8_arm | 10 | 2 | 1 |  |
| mu1.2_arm | 10 | 1 | 0 |  |
| mu0.8_arm_dry0.2 | 10 | 0 | 2 |  |
| mu1.2_arm_dry0.2 | 10 | 1 | 0 |  |
| soft_only | 10 | 0 | 0 |  |

## settle_tgt (target 10-19)
as is: 9 of 10 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| mu0.8_arm | 10 | 5 | 0 |  |
| mu1.2_arm | 10 | 1 | 0 |  |
| mu0.8_arm_dry0.2 | 10 | 3 | 1 |  |

## settle_pre (pretrain 0-9)
as is: 10 of 10 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| mu0.8_arm | 10 | 4 | 0 |  |
| mu1.2_arm | 10 | 2 | 0 |  |
| mu0.8_arm_dry0.2 | 10 | 3 | 0 |  |

Totals over the 30 pairs: mu0.8_arm 12, mu1.2_arm 4, mu0.8_arm_dry0.2 9 changes.
Friction alone (Scout, knob, pads and fingers 0.8): 11 of 20; friction and armature: 6 of 20 on the same seeds (pjl/candidates.md, C01, flips).
