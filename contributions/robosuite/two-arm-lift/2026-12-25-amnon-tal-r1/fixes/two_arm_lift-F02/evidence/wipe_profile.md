| version | robot | seed | steps counted as an arm collision (penalty) | markers wiped | _get_wipe_information calls | time in reward(), ms (profiled) | rest of step(), ms (profiled) |
|---|---|---|---|---|---|---|---|
| as_is | Sawyer | 0 | 200/200 | 0 | 200 | 5 | 1115 |
| as_is | Sawyer | 1 | 200/200 | 0 | 200 | 5 | 1099 |
| as_is | Sawyer | 2 | 200/200 | 0 | 200 | 5 | 1143 |
| as_is | Sawyer | 3 | 200/200 | 0 | 200 | 5 | 1112 |
| fixed | Sawyer | 0 | 8/200 | 0 | 392 | 85 | 1093 |
| fixed | Sawyer | 1 | 18/200 | 0 | 382 | 82 | 1077 |
| fixed | Sawyer | 2 | 90/200 | 0 | 310 | 53 | 1116 |
| fixed | Sawyer | 3 | 4/200 | 0 | 396 | 87 | 1067 |
| as_is | Panda | 0 | 27/200 | 0 | 373 | 82 | 1087 |
| as_is | Panda | 1 | 53/200 | 0 | 347 | 71 | 1067 |
| as_is | Panda | 2 | 30/200 | 0 | 370 | 81 | 1065 |
| as_is | Panda | 3 | 75/200 | 0 | 325 | 62 | 1060 |
