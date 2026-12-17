# Fix review pickplace-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | All five undersized upright mesh disks now enclose their vertices automatically. Lemon is unchanged and all nine Lift trajectory pairs match. | runs/review/audit.txt, notes.md and stats.txt |
| F2 | yes | Worst median runtime increase was 0.87% on Lift, below 5%. Median peak RSS never increased across four comparisons including overlapping Sawyer. | runs/review/stats.txt and trial.py |
| F3 | yes | Placement reads the model sites before integration. The sampler and MuJoCo convex collision logic behave as intended. | runs/review/notes.md source trace |
| F4 | yes | Both patch paths removed 10.036 mm interobject overlap. The separate floor contact remains. All 267 enabled tests and style checks passed and the independently rendered clip matched byte for byte. | runs/review/geometry.txt, audit.txt, new.tests, tests.sh and tests.log |
| F5 | yes | Each radius is minimal at 0.1 mm precision. The patch adds only a regression test beyond the five data edits. | runs/review/audit.py and audit.txt, fix.diff |

## outcome
approve
returned before: no
