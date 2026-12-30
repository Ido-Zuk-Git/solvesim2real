Slip = the nut goes at least 2 mm deeper than its turning explains within 0.2 s, on the bolt (scripts/slip_table.py). fastened = the benchmark's own count at the end of the recorded motion.

## Fresh layouts (39, 40, 41, 43, 44: not used in any design run of this round)

| version | run | nuts fastened | on bolt at end | slips >= 2 mm | s unpushed | mm slip in them | s pushed > 20 N | mm slip in them | unpushed releases | of them slipping >= 1 mm | PhysX errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| as shipped | r_asis-39 | 1 | 3 | 1 | 26.2 | 2.9 | 0.0 | 0.0 | 4 | 0 | 0 |
| as shipped | r_asis-40 | 1 | 1 | 2 | 58.0 | 4.2 | 0.2 | 1.3 | 8 | 1 | 0 |
| as shipped | r_asis-41 | 3 | 3 | 2 | 195.4 | 2.5 | 0.0 | 0.0 | 29 | 1 | 0 |
| as shipped | r_asis-43 | 2 | 3 | 2 | 24.8 | 5.6 | 0.0 | 0.0 | 4 | 0 | 0 |
| as shipped | r_asis-44 | 2 | 2 | 4 | 17.4 | 0.9 | 0.8 | 24.4 | 5 | 1 | 0 |
| **as shipped** | **all** | **9** | **12** | **11** | **321.8** | **16.1** | **1.0** | **25.7** | **50** | **3** | **0** |
| fix | r_fix-39 | 0 | 3 | 0 | 26.0 | -0.8 | 0.0 | 0.0 | 4 | 0 | 0 |
| fix | r_fix-40 | 0 | 1 | 0 | 46.0 | -0.6 | 2.4 | -0.1 | 14 | 0 | 0 |
| fix | r_fix-41 | 2 | 2 | 1 | 100.4 | 3.3 | 0.0 | 0.0 | 92 | 1 | 0 |
| fix | r_fix-43 | 0 | 2 | 0 | 21.2 | -0.4 | 0.0 | 0.0 | 2 | 0 | 0 |
| fix | r_fix-44 | 0 | 0 | 0 | 2.6 | -0.1 | 0.2 | -0.2 | 2 | 0 | 0 |
| **fix** | **all** | **2** | **8** | **1** | **196.2** | **1.3** | **2.6** | **-0.2** | **114** | **1** | **0** |

## Layouts used while the design was chosen (8, 36, 37, 38)

| version | run | nuts fastened | on bolt at end | slips >= 2 mm | s unpushed | mm slip in them | s pushed > 20 N | mm slip in them | unpushed releases | of them slipping >= 1 mm | PhysX errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| as shipped | as_is | 3 | 3 | 6 | 50.6 | 1.7 | 1.8 | 33.4 | 10 | 2 | 0 |
| as shipped | r_asis-36 | 3 | 3 | 3 | 25.0 | 7.6 | 0.0 | 0.0 | 4 | 1 | 0 |
| as shipped | r_asis-37 | 3 | 3 | 4 | 86.2 | 4.6 | 0.6 | 9.5 | 12 | 2 | 0 |
| as shipped | r_asis-38 | 3 | 3 | 10 | 82.6 | 4.6 | 2.4 | 33.9 | 7 | 1 | 0 |
| **as shipped** | **all** | **12** | **12** | **23** | **244.4** | **18.5** | **4.8** | **76.8** | **33** | **6** | **0** |
| fix | r_fix-8 | 1 | 1 | 2 | 20.6 | 2.1 | 0.2 | -0.0 | 33 | 0 | 0 |
| fix | r_fix-36 | 1 | 1 | 1 | 44.8 | 1.4 | 2.2 | 0.0 | 9 | 0 | 0 |
| fix | r_fix-37 | 0 | 0 | 0 | 4.6 | 0.3 | 0.0 | 0.0 | 2 | 0 | 0 |
| fix | r_fix-38 | 2 | 2 | 2 | 50.2 | 0.1 | 2.0 | -0.0 | 59 | 2 | 0 |
| **fix** | **all** | **4** | **4** | **5** | **120.2** | **3.9** | **4.4** | **-0.0** | **103** | **2** | **0** |

## The first round's fix (32/96 iterations) on the same layouts, for comparison

| version | run | nuts fastened | on bolt at end | slips >= 2 mm | s unpushed | mm slip in them | s pushed > 20 N | mm slip in them | unpushed releases | of them slipping >= 1 mm | PhysX errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| first round | r_key-8 | 2 | 2 | 2 | 58.8 | 1.4 | 3.2 | -0.0 | 57 | 0 | 0 |
| first round | r_fix-36 | 0 | 0 | 0 | 27.6 | -0.0 | 0.0 | 0.0 | 2 | 0 | 0 |
| first round | r_fix-37 | 0 | 1 | 0 | 18.4 | 1.6 | 0.6 | -0.0 | 11 | 0 | 0 |
| first round | r_fix-38 | 0 | 0 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0 | 0 | 0 |
| first round | r_fix-39 | 0 | 3 | 0 | 25.0 | -1.3 | 0.0 | 0.0 | 4 | 1 | 0 |
| first round | r_fix-40 | 0 | 0 | 0 | 10.0 | -0.9 | 0.0 | 0.0 | 3 | 0 | 0 |
| first round | r_fix-41 | 0 | 0 | 0 | 2.6 | 1.9 | 0.0 | 0.0 | 2 | 0 | 0 |
| first round | r_fix-43 | 0 | 2 | 0 | 18.8 | -0.4 | 0.0 | 0.0 | 3 | 0 | 0 |
| first round | r_fix-44 | 1 | 1 | 1 | 6.2 | 0.1 | 0.2 | -0.1 | 20 | 0 | 0 |
| **first round** | **all** | **3** | **9** | **3** | **167.4** | **2.4** | **4.0** | **-0.1** | **102** | **1** | **0** |
