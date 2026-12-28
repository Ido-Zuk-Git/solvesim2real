# Results as is, with the fix, with the demo correction
`bash evidence/results.sh OUT fix.diff` (all 90 seeds; recorded demonstrations replayed in closed loop)

| seeds | as is succeed | fix succeed | fix: success to failure | fix: failure to success | demo: success to failure | demo: failure to success |
|---|---|---|---|---|---|---|
| target 0-59 | 53 | 21 | 32 | 0 | 19 | 2 |
| pretrain 0-29 | 30 | 16 | 14 | 0 | 10 | 0 |
| all 90 | 83 | 37 | 46 | 0 | 29 | 2 |
