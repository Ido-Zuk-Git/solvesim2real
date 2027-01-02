Largest joint motion (rad) in 1 s of zero actions after a state was set, as is / with the fix; `*`: the arm is stopped.
flattened, set_state: the state from before the stop; same_time: the same with the present time; qpos_only: only the arm's joints written; stopped_state: a state saved after the crossing.

| robot | seed | stopped before | flattened | set_state | same_time | qpos_only | stopped_state | rounding of a step (rad) | control steps whose stop pose is not the first one |
|---|---|---|---|---|---|---|---|---|---|
| Panda | 3 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.239 / 0.0001* | 2.2e-16 | 0 |
| Panda | 4 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.558 / 0.0001* | 1.1e-16 | 0 |
| PandaOmron | 3 | True | 0.1846 / 0.1846 | 0.1846 / 0.1846 | 0.1846 / 0.1846 | 0.0184 / 0.019 | 1.5817 / 0.0014* | 2.2e-16 | 0 |
| PandaOmron | 4 | True | 0.1868 / 0.1868 | 0.1868 / 0.1868 | 0.1868 / 0.1868 | 0.0191 / 0.0192 | 0.6958 / 0.0033* | 2.2e-16 | 0 |
| XArm7 | 3 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.1627 / 0.0001* | 2.2e-16 | 0 |
| XArm7 | 4 | False | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.732 / 0.732 | 0.0e+00 | 0 |
| IIWA | 3 | True | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0 / 0.0 | 0.906 / 0.0001* | 2.2e-16 | 0 |
| IIWA | 4 | True | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0 / 0.0 | 1.2013 / 0.0* | 2.2e-16 | 0 |
| Panda:nolite | 3 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.239 / 0.0001* | 2.2e-16 | 0 |
| Panda:nolite | 4 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.558 / 0.0001* | 1.1e-16 | 0 |
| Panda:rk4 | 3 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.2367 / 0.0005* | 1.9e-04 | 368 |
| Panda:rk4 | 4 | True | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.5684 / 0.0003* | 1.4e-04 | 0 |
