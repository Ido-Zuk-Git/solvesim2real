# 1. cost.py, finished (scripts/cost_call.sh; pairs: cost_pairs.jsonl)

pass: run time +1.1 % (98 % interval -0.7 to +3.7 %, limit 5 %) over 4 environments, 40 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| replay | 5 | 109.85 | 111.14 | +1.1 % | 6569 | 6184 |
| replay_4_envs | 5 | 111.97 | 120.04 | +1.9 % | nan | nan |
| own_controller | 5 | 88.25 | 89.54 | +2.1 % | 6582 | 6172 |
| insert_key | 5 | 56.83 | 56.63 | -0.3 % | 7250 | 7250 |

with the interval of each environment (scripts/cost_read.py):

| environment | pairs | without s | with s | difference | 98 % interval | rule | without MB | with MB |
|---|---|---|---|---|---|---|---|---|
| replay | 5 | 109.85 | 111.14 | +1.1 % | -8.5 to +5.7 % | open | 6569 | 6184 |
| replay_4_envs | 5 | 111.97 | 120.04 | +1.9 % | -2.0 to +7.3 % | open | nan | nan |
| own_controller | 5 | 88.25 | 89.54 | +2.1 % | -0.5 to +9.4 % | open | 6582 | 6172 |
| insert_key | 5 | 56.83 | 56.63 | -0.3 % | -7.2 to +5.3 % | open | 7250 | 7250 |

all together, 20 pairs: +1.1 % (-0.7 to +3.7 %) pass

by seed (difference in %):
replay 0:+5.7 1:+1.1 2:+1.2 3:-5.7 4:-8.5
replay_4_envs 0:-2.0 1:+1.9 2:+1.1 3:+7.3 4:+3.1
own_controller 0:+9.4 1:+2.1 2:-0.5 3:+5.7 4:-0.5
insert_key 0:-7.2 1:+5.3 2:-0.3 3:-0.3 4:-0.9

# 2. cost.py on fasten_screws alone, without insert_key, fresh runs (scripts/cost_call_nuts.sh; pairs: cost_nuts_pairs.jsonl)

Pooled verdict reached after 12 pairs; stopped by hand while it took further pairs of its own for replay_4_envs, so cost.py wrote no line. Read with its own rule:

| environment | pairs | without s | with s | difference | 98 % interval | rule | without MB | with MB |
|---|---|---|---|---|---|---|---|---|
| replay | 4 | 107.16 | 107.14 | +0.8 % | -1.4 to +1.4 % | pass | 6572 | 6172 |
| replay_4_envs | 10 | 112.98 | 117.22 | +3.5 % | +1.6 to +5.5 % | open | nan | nan |
| own_controller | 4 | 89.74 | 91.57 | +1.4 % | -3.0 to +9.8 % | open | 6593 | 6182 |

all together, 12 pairs: +1.7 % (+0.2 to +4.2 %) pass

by seed (difference in %):
replay 0:-1.4 1:+1.3 2:+1.4 3:+0.2
replay_4_envs 0:+3.0 1:+4.2 2:+4.0 3:+5.5 4:+7.6 5:+0.8 6:+2.4 7:+3.0 8:+4.4 9:+0.4
own_controller 0:-3.0 1:+2.0 2:+0.8 3:+9.8

# 3. Without start-up

4 environments, 300 control steps (scripts/multi_steps.py):

| run | layouts | ms/step without | with | difference | steps at 64 iterations | the check, ms/step |
|---|---|---|---|---|---|---|
| cost2 0 | [3, 4, 47, 0] | 255.6 | 249.4 | -2.4 % | 12 % | 3.28 |
| cost2 1 | [4, 47, 0, 8] | 256.6 | 264.5 | +3.1 % | 15 % | 3.46 |
| cost2 2 | [47, 0, 8, 42] | 219.0 | 235.3 | +7.4 % | 15 % | 3.06 |
| cost2 3 | [0, 8, 42, 43] | 236.2 | 259.7 | +9.9 % | 17 % | 3.32 |
| cost2 4 | [8, 42, 43, 44] | 233.4 | 244.1 | +4.6 % | 14 % | 3.17 |
| cost3 0 | [3, 4, 47, 0] | 236.6 | 246.9 | +4.4 % | 12 % | 3.23 |
| cost3 1 | [4, 47, 0, 8] | 234.6 | 249.8 | +6.5 % | 15 % | 3.24 |
| cost3 2 | [47, 0, 8, 42] | 230.7 | 253.9 | +10.1 % | 15 % | 3.2 |
| cost3 3 | [0, 8, 42, 43] | 236.4 | 258.4 | +9.3 % | 17 % | 3.38 |
| cost3 4 | [8, 42, 43, 44] | 222.9 | 251.9 | +13.0 % | 14 % | 3.31 |
| cost3 5 | [42, 43, 44, 45] | 238.1 | 243.8 | +2.4 % | 16 % | 3.13 |
| cost3 6 | [43, 44, 45, 46] | 234.5 | 245.6 | +4.7 % | 14 % | 3.15 |
| cost3 7 | [44, 45, 46, 3] | 225.1 | 238.2 | +5.8 % | 10 % | 3.0 |
| cost3 8 | [45, 46, 3, 4] | 236.1 | 250.7 | +6.2 % | 12 % | 3.15 |
| cost3 9 | [46, 3, 4, 47] | 248.6 | 254.6 | +2.4 % | 10 % | 3.28 |

median +5.8 %, 15 pairs

1 environment, time of the episode (scripts/step_cost.py):

replay cost2 0: 78.1 -> 82.3 s (+5.4 %)
replay cost2 1: 84.4 -> 86.1 s (+2.0 %)
replay cost2 2: 75.7 -> 75.9 s (+0.3 %)
replay cost2 3: 65.0 -> 59.9 s (-7.8 %)
replay cost2 4: 68.2 -> 59.6 s (-12.6 %)
replay cost3 0: 70.3 -> 70.7 s (+0.6 %)
replay cost3 1: 74.9 -> 76.9 s (+2.7 %)
replay cost3 2: 75.9 -> 78.3 s (+3.2 %)
replay cost3 3: 67.1 -> 65.3 s (-2.7 %)
replay: median +0.6 %, 9 pairs
own_controller cost2 0: 55.0 -> 63.1 s (+14.7 %)
own_controller cost2 1: 62.7 -> 65.1 s (+3.8 %)
own_controller cost2 2: 53.4 -> 53.4 s (+0.0 %)
own_controller cost2 3: 49.9 -> 56.6 s (+13.4 %)
own_controller cost2 4: 54.5 -> 54.3 s (-0.4 %)
own_controller cost3 0: 55.0 -> 53.6 s (-2.5 %)
own_controller cost3 1: 56.2 -> 57.6 s (+2.5 %)
own_controller cost3 2: 57.9 -> 59.3 s (+2.4 %)
own_controller cost3 3: 49.2 -> 57.0 s (+15.9 %)
own_controller: median +2.5 %, 9 pairs
