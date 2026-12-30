# Probes: other coefficients, paces and press control (pjl/flip.py --push)

## Coefficients and the pad value alone (scene pace)

as is: 20 of 20 succeed

| push | pairs | success to failure | failure to success | changed seeds | |
|---|---|---|---|---|---|
| mu039 | 20 | 9 | 0 | scene: 1, 6, 7, 11, 24, 31; two_lines: 1, 9, 26 |  |
| mu100 | 20 | 20 | 0 | scene: 1, 4, 6, 7, 8, 11, 13, 14, 24, 31; two_lines: 1, 2, 4, 5, 6, 9, 16, 22, 26, 29 |  |
| pad002 | 20 | 0 | 0 | none | changes nothing at all in scene, two_lines: not tested there |

## Coefficients at three other paces

as is: 30 of 30 succeed

| push | pairs | success to failure | failure to success | changed seeds | |
|---|---|---|---|---|---|
| mu039 | 30 | 0 | 0 | none |  |
| mu100 | 30 | 30 | 0 | press4_move10: 1, 4, 6, 7, 8, 11, 13, 14, 24, 31; press5_move12: 1, 4, 6, 7, 8, 11, 13, 14, 24, 31; press6_move30: 1, 4, 6, 7, 8, 11, 13, 14, 24, 31 |  |

## Lighter presses

as is: 18 of 18 succeed

| push | pairs | success to failure | failure to success | changed seeds | |
|---|---|---|---|---|---|
| mu095 | 18 | 9 | 0 | press1_move20: 1, 4, 6; press2_move30: 1, 4, 6; press3_move50: 1, 4, 6 |  |

## Press control near 6 N

as is: 10 of 10 succeed

| push | pairs | success to failure | failure to success | changed seeds | |
|---|---|---|---|---|---|
| mu095 | 10 | 0 | 0 | none |  |
