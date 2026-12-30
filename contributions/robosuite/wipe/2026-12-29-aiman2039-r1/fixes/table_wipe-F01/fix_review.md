# Fix review table_wipe-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | `WipeArena` is built only by `Wipe`; the new value acts with every robot that reached the table, also ones the Corrector did not run (XArm7, Baxter, Tiago), at 50 Hz and without hard reset; 34 of 34 rollouts of 17 other environments stay bit-identical, and a friction set by the user is kept | runs/review/reach/, runs/review/generality_*.json, runs/review/sweep.md (equal to evidence/sweep.md) |
| F2 | yes | pass: run time -0.5 % (98 % interval -3.1 to +3.9 %, limit 5 %), nothing open; two constants change, no computation is added | runs/review/cost/cost.md |
| F3 | yes | the wrong number is the whiteboard's own default and is changed there; the engine's maximum rule is documented; the shared `TableArena` default stays 1; a pad-side value would override a lower friction set by the user | wipe.py:24, wipe_arena.py:27, MuJoCo 3.9.0 docs "Contact parameters" |
| F4 | yes | friction/press is 0.22 while wiping (0.03 as is); fresh flip tests repeat the counts; the upstream tests do not change; the value's sources were read again; the PR text gives the case's and the Judge's counts and directions | runs/review/forces_fixed.json, runs/review/flips_*/flips.md, runs/review/suite.json |
| F5 | yes | two numbers, no knob, flag or code path; the second one only keeps the same whiteboard from having two values | fix.diff |

## outcome
approve
returned before: no

## remarks
- 0.22 is a stand-in: dry felt on steel or cast iron, from a table that calls its values "very general in nature". No verified measurement of an eraser on a whiteboard was found. It lies at the low end of the range you asked for, and the PR text says what it is.
- The effect is much smaller than with the demo's 0.95: only the scene's slow program loses runs (8 of 20 on each of two sets). Three faster programs lose 0 of 30. The PR text says so.
- A program that controls its press near 6 N loses 0 of 10 (`fix.md`; not repeated here). The PR text does not mention this test.
- Peak forces rise. In seed 2 the landing peak goes from 53.5 to 71.9 N, above the environment's 60 N limit for 5 physics steps (10 ms); the control-step values in `fix.md` do not show this. With the faster programs the largest press goes from 47.2 to 79.2 N, and the most control steps over the limit in one run from 1 to 4. The PR text says that results will differ, but not that peak forces rise.
- isort was not confirmed here: it reported both files when run on a folder holding only them, probably because it could not recognise the robosuite package there, and a repeat on the full tree was not permitted. The fix changes no import line. black passes.
- NutAssembly shows +6.3 % in my timing with bit-identical trajectories; `cost.py` counts it as noise.
- SpotWithArm never reached the table in my rollouts, so it was not tested. Two upstream test files do not import here (`h5py` is missing).

## checks_run
```bash
# paths: F=pjl/fixes/table_wipe-F01, R=$F/runs/review; scripts and full commands are kept in $R (go.sh, cost.sh)
sim/tools/upstream                                             # moved: false
git -C pjl/fixes/runs/upstream merge-base pjl/table_wipe-F01 5ce6643f3092   # the pinned commit; branch diff = fix.diff = current.diff
curl .../pulls?state=open ; git merge-tree per pull request    # 93 open; 822 and 786 change wipe.py; both, 867 and 878 merge cleanly
pytest tests/test_environments/test_wipe_reward.py             # on the fix merged with 822: 1 passed
curl roymech, physics.info, engineeringtoolbox                 # felt/steel dry 0.22; wood/felt 0.29 and 0.22; ice/steel 0.03
ffmpeg frames of $F/evidence/key.mp4                           # as is | fixed, from above; the fixed pad lags
bash $R/go.sh                                                  # the next eight lines
#   run.py seed 2 as is, --diff fix.diff, --base current.diff  # baseline hash; both fixed runs 226cf5b9bc91...
#   measure.py                                                 # same numbers as the evidence
#   generality.py on both exports                              # Baxter, Tiago, Panda hard_reset=False: 0.03 -> 0.22
#   flip.py --fresh, the case's seeds                          # 8 of 20 success to failure, 0 back, harmless 1 of 40; rows identical
#   flip.py --fresh, last third (10 panda seeds the Corrector did not run)  # 8 of 20, 0 back, harmless 0 of 40
#   flip.py --fresh on pull request 878                        # 9 of 20, 0 back, harmless 0 of 40; rows identical
#   flip.py --fresh, three faster programs, last-third seeds   # 0 of 30, harmless 0 of 60
#   sweep.py ; suite.py --sample 30                            # sweep identical to evidence; changed: [], sample disagrees: []
reach.py on both exports                                       # XArm7, Baxter, Panda 50 Hz: 0.03 -> 0.22; SpotWithArm no contact
peaks.py                                                       # largest press 53.5 -> 71.9 N, at 1.95 s
side_effects.py on my flip runs                                # case row equal to the evidence
snippet of the PR text                                         # prints 0.22 0.005 0.0001
black 22.10.0 --check                                          # 2 files unchanged
isort 5.13.2 --check                                           # fails on the two-file folder; full tree not run (see remarks)
bash $R/cost.sh                                                # pass, -0.5 % (-3.1 to +3.9 %)
```
