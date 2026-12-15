# In-process cost of the fix while an object is held (scripts/profile_hold.py, Lift, Panda, seed 0, held state after the scripted lift)

The settings alternate inside one process in the same held state, so machine noise between processes cancels. `0` = as is; `10` = NoSlip 10 (rejected design); `impX` = impratio X while held (final design: imp10000).

## Blocks of 40 env.steps per setting, the first 5 of each block not timed (--block 40 --hold 32) (alt_block_panda.json; held at start/end: True/True, lifted: True)

| setting | env.step mean ms | vs first | step1+step2 ms per env.step | _pre_action ms | _object_held ms (wrapped) | solver iterations (mean) | n |
|---|---|---|---|---|---|---|---|
| 0 | 11.173 | +0.0 % | 2.415 | 8.239 | 0.067 | 1.02 | 140 |
| 10 | 12.291 | +10.0 % | 3.226 | 8.523 | 0.070 | 9.50 | 140 |
| imp1000 | 11.378 | +1.8 % | 2.475 | 8.363 | 0.071 | 1.59 | 140 |
| imp10000 | 11.517 | +3.1 % | 2.574 | 8.411 | 0.070 | 2.24 | 140 |

_object_held alone: 13.5 µs per call.

## Setting alternating at every env.step (--hold 16) (alt_default.json; held at start/end: True/True, lifted: True)

| setting | env.step mean ms | vs first | step1+step2 ms per env.step | _pre_action ms | _object_held ms (wrapped) | solver iterations (mean) | n |
|---|---|---|---|---|---|---|---|
| 0 | 6.942 | +0.0 % | 1.571 | 5.060 | 0.040 | nan | 80 |
| 10 | 7.396 | +6.5 % | 1.997 | 5.081 | 0.041 | nan | 80 |
| imp1000 | 6.821 | -1.7 % | 1.575 | 4.936 | 0.041 | nan | 80 |
| imp10000 | 6.897 | -0.6 % | 1.570 | 5.013 | 0.045 | nan | 80 |

_object_held alone: 8.0 µs per call.

## NoSlip iteration count, alternating every env.step (v5 export, _object_held with np.isin) (panda_s0_iters.json; held at start/end: True/True, lifted: True)

| setting | env.step mean ms | vs first | step1+step2 ms per env.step | _pre_action ms | _object_held ms (wrapped) | solver iterations (mean) | n |
|---|---|---|---|---|---|---|---|
| 0 | 8.035 | +0.0 % | 1.852 | 5.710 | 0.165 | nan | 40 |
| 1 | 8.264 | +2.9 % | 2.220 | 5.580 | 0.161 | nan | 40 |
| 2 | 8.594 | +7.0 % | 2.309 | 5.816 | 0.156 | nan | 40 |
| 3 | 8.553 | +6.5 % | 2.323 | 5.742 | 0.173 | nan | 40 |
| 5 | 8.892 | +10.7 % | 2.406 | 5.978 | 0.162 | nan | 40 |
| 10 | 8.669 | +7.9 % | 2.350 | 5.830 | 0.182 | nan | 40 |

_object_held alone: 61.3 µs per call.

## v6 export (lookup-table _object_held), NoSlip 0 vs 10 (panda_s0_v6.json; held at start/end: True/True, lifted: True)

| setting | env.step mean ms | vs first | step1+step2 ms per env.step | _pre_action ms | _object_held ms (wrapped) | solver iterations (mean) | n |
|---|---|---|---|---|---|---|---|
| 0 | 12.744 | +0.0 % | 2.819 | 9.356 | 0.075 | nan | 120 |
| 10 | 13.660 | +7.2 % | 3.550 | 9.519 | 0.076 | nan | 120 |

_object_held alone: 11.5 µs per call.

