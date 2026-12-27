7 of 20 results change (7 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips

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
| demo | 35 | success | success | success | success |
| demo | 36 | success | success | success | success |
| demo | 37 | success | success | success | success |
| demo | 38 | success | success | success | success |
| demo | 39 | success | success | success | success |

seeds 10-19: 2 of 10 results change (2 success to failure, 0 failure to success); a harmless change flips 0 of 20: unclear
seeds 0-9_demo_and_fresh: 0 of 20 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 40: does not flip

Counts against the runs as is (flip.py --push; fix = this fix alone, both = with plate_push_swap-F01, no_delay = this fix with delay 0):

demo seeds 20-39
as is: 20 of 20 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| no_delay | 20 | 1 | 0 |  |
| both | 20 | 8 | 0 |  |

demo seeds 0-19
as is: 20 of 20 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| fix | 20 | 2 | 0 |  |
| both | 20 | 2 | 0 |  |

demo seeds 40-59
as is: 19 of 20 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| fix | 20 | 5 | 1 |  |
| both | 20 | 5 | 1 |  |

Seeds whose result changes (demo 0-59):
fix: 60 seeds, success to failure [12, 19, 20, 21, 22, 25, 26, 28, 33, 41, 49, 55, 56, 57], failure to success [52]
both: 60 seeds, success to failure [12, 19, 20, 21, 22, 25, 26, 28, 33, 35, 41, 49, 55, 56, 57], failure to success [52]
no_delay: 20 seeds, success to failure [27], failure to success []
