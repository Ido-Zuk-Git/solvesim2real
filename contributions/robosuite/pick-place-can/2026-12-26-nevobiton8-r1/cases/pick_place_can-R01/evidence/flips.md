Main test (middle third, demo seeds 20-39):

9 of 20 results change (9 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips

| scene | seed | as_is | fix | harmless1 | harmless2 |
|---|---|---|---|---|---|
| demo | 20 | success | failure (flip) | success | success |
| demo | 21 | success | failure (flip) | success | success |
| demo | 22 | success | failure (flip) | success | success |
| demo | 23 | success | success | success | success |
| demo | 24 | success | success | success | success |
| demo | 25 | success | failure (flip) | success | success |
| demo | 26 | success | failure (flip) | success | success |
| demo | 27 | success | success | success | success |
| demo | 28 | success | failure (flip) | success | success |
| demo | 29 | success | success | success | success |
| demo | 30 | success | success | success | success |
| demo | 31 | success | success | success | success |
| demo | 32 | success | success | success | success |
| demo | 33 | success | failure (flip) | success | success |
| demo | 34 | success | success | success | success |
| demo | 35 | success | failure (flip) | success | success |
| demo | 36 | success | failure (flip) | success | success |
| demo | 37 | success | success | success | success |
| demo | 38 | success | success | success | success |
| demo | 39 | success | success | success | success |

## demo seeds 10-19, pairs the final demo.diff had not been tested on

3 of 10 results change (3 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips

| scene | seed | as_is | fix | harmless1 | harmless2 |
|---|---|---|---|---|---|
| demo | 10 | success | success | success | success |
| demo | 11 | success | failure (flip) | success | success |
| demo | 12 | success | failure (flip) | success | success |
| demo | 13 | success | success | success | success |
| demo | 14 | success | success | success | success |
| demo | 15 | success | success | success | success |
| demo | 16 | success | success | success | success |
| demo | 17 | success | success | success | success |
| demo | 18 | success | success | success | success |
| demo | 19 | success | failure (flip) | success | success |

## seeds 0-9 of both variants (first third)

0 of 20 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 40: does not flip

| scene | seed | as_is | fix | harmless1 | harmless2 |
|---|---|---|---|---|---|
| fresh | 0 | success | success | success | success |
| demo | 0 | success | success | success | success |
| fresh | 1 | success | success | success | success |
| demo | 1 | success | success | success | success |
| fresh | 2 | success | success | success | success |
| demo | 2 | success | success | success | success |
| fresh | 3 | success | success | success | success |
| demo | 3 | success | success | success | success |
| fresh | 4 | success | success | success | success |
| demo | 4 | success | success | success | success |
| fresh | 5 | success | success | success | success |
| demo | 5 | success | success | success | success |
| fresh | 6 | success | success | success | success |
| demo | 6 | success | success | success | success |
| fresh | 7 | success | success | success | success |
| demo | 7 | success | success | success | success |
| fresh | 8 | success | success | success | success |
| demo | 8 | success | success | success | success |
| fresh | 9 | success | success | success | success |
| demo | 9 | success | success | success | success |

## fresh seeds 10-19 (middle third)

3 of 10 results change (3 success to failure, 0 failure to success); a harmless change flips 2 of 20: unclear

| scene | seed | as_is | fix | harmless1 | harmless2 |
|---|---|---|---|---|---|
| fresh | 10 | success | success | success | success |
| fresh | 11 | failure | failure | success (flip) | failure |
| fresh | 12 | success | success | success | success |
| fresh | 13 | success | failure (flip) | success | success |
| fresh | 14 | success | success | success | success |
| fresh | 15 | success | failure (flip) | success | success |
| fresh | 16 | success | success | success | success |
| fresh | 17 | success | failure (flip) | success | failure (flip) |
| fresh | 18 | success | success | success | success |
| fresh | 19 | success | success | success | success |

## parts and delay, demo seeds 20-39 (counts only)

as is: 20 of 20 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| no_delay | 20 | 0 | 0 |  |
| delay_only | 20 | 4 | 0 |  |
| delay_100ms | 20 | 1 | 0 |  |
| delay_150ms | 20 | 7 | 0 |  |

## finger coupling (P3), demo seeds 0-39 (counts only): demo.diff without the joint equality against demo.diff

as is: 40 of 40 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| no_coupling | 40 | 12 | 0 |  |
| demo | 40 | 12 | 0 |  |
