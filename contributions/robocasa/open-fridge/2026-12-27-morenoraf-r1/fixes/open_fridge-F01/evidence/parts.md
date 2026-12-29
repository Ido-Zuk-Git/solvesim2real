# Each part alone, and the case's demo (fully loaded door), on the 19 episodes that the fix changes

Single door, seeds 0,2,7,13,15,18,24,25,36,38,41,47,48:

as is: 13 of 13 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| seal | 13 | 2 | 0 |  |
| mass | 13 | 12 | 0 |  |
| loaded_demo | 13 | 4 | 0 |  |

French doors, seeds 3,10,11,19,25,29:

as is: 6 of 6 succeed

| push | pairs | success to failure | failure to success | |
|---|---|---|---|---|
| seal | 6 | 1 | 0 |  |
| mass | 6 | 6 | 0 |  |
| loaded_demo | 6 | 4 | 0 |  |

Mass alone leaves unchanged: single door 48. Seal alone changes: single door 2, 24; French 10. From the run.json files in runs/ret/parts_single and runs/ret/parts_french.
