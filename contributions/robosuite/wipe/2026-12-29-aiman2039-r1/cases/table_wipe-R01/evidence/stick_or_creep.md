# How the corrected runs fail (evidence/stick_or_creep.py)

Speeds are distance moved in 1 s windows. `sticks`: under 0.2 mm/s in at least 90 % of the wiping time; `creeps`: in under 10 %; `both`: between.

20 runs: 18 sticks, 1 creeps, 1 both

| layout | seed | marks left | end | time at rest % | median speed mm/s | 90th pct speed mm/s | path mm | median press N | friction/press | class |
|---|---|---|---|---|---|---|---|---|---|---|
| panda | 2 | 79 | time_out | 100 | 0.07 | 0.07 | 2 | 46.6 | 0.61 | sticks |
| panda | 3 | 85 | time_out | 100 | 0.04 | 0.04 | 1 | 26.9 | 0.54 | sticks |
| panda | 9 | 87 | time_out | 100 | 0.07 | 0.07 | 2 | 25.2 | 0.94 | sticks |
| panda | 12 | 92 | time_out | 100 | 0.02 | 0.02 | 1 | 13.0 | 0.44 | sticks |
| panda | 16 | 91 | time_out | 47 | 0.39 | 1.03 | 9 | 6.6 | 0.95 | both |
| panda | 22 | 94 | time_out | 100 | 0.08 | 0.08 | 2 | 45.9 | 0.68 | sticks |
| panda | 27 | 82 | time_out | 100 | 0.04 | 0.04 | 1 | 20.3 | 0.83 | sticks |
| panda | 30 | 91 | time_out | 100 | 0.01 | 0.01 | 0 | 7.5 | 0.76 | sticks |
| panda | 33 | 81 | time_out | 99 | 0.07 | 0.07 | 2 | 42.1 | 0.63 | sticks |
| panda | 35 | 92 | time_out | 100 | 0.07 | 0.07 | 2 | 40.9 | 0.64 | sticks |
| two_lines | 7 | 94 | time_out | 99 | 0.06 | 0.06 | 2 | 37.5 | 0.67 | sticks |
| two_lines | 11 | 62 | time_out | 100 | 0.07 | 0.07 | 2 | 45.6 | 0.64 | sticks |
| two_lines | 12 | 87 | time_out | 100 | 0.03 | 0.03 | 1 | 19.2 | 0.60 | sticks |
| two_lines | 18 | 82 | time_out | 100 | 0.03 | 0.03 | 1 | 24.6 | 0.49 | sticks |
| two_lines | 19 | 75 | time_out | 0 | 2.08 | 5.52 | 64 | 6.0 | 0.95 | creeps |
| two_lines | 21 | 89 | time_out | 100 | 0.03 | 0.03 | 1 | 18.4 | 0.53 | sticks |
| two_lines | 24 | 72 | time_out | 100 | 0.05 | 0.05 | 1 | 29.6 | 0.69 | sticks |
| two_lines | 25 | 93 | time_out | 100 | 0.09 | 0.09 | 2 | 46.3 | 0.82 | sticks |
| two_lines | 27 | 88 | time_out | 100 | 0.06 | 0.06 | 2 | 42.0 | 0.58 | sticks |
| two_lines | 28 | 89 | time_out | 100 | 0.06 | 0.06 | 2 | 39.1 | 0.63 | sticks |
