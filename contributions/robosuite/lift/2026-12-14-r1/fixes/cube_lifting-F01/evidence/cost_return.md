# Run time on full-length held episodes (return point 1)

All runs from the workspace root, one process per run, one at a time, OMP/OPENBLAS/MKL threads = 1, interleaved per repetition (A, then the other configs, then A again).
Exports (built by `pjl/run.py` from the diffs):
- A = as is, `robosuite-5ce6643f3092-pinned-nodiff`;
- F = the fix as reviewed (impratio only, the previous fix.diff), `pinned-df2f85d3da480b18`;
- P = the clear_objects change only (runs/ret/park.diff), `pinned-c465204dfbb35297`;
- FP = **the final fix** (impratio + clear_objects; the current fix.diff = runs/ret/fixpark.diff), `pinned-6e285116fb5e8dd7`.

Timing script: `scripts/time_settings.sh OUT REPS "name export args" ...`, which runs `scripts/grasp_time.py`. That is a copy of the Reviewer's runs/review/grasp_run.py (same policy and timing: grasp, lift 0.15 m, hold to the end of the episode; `process_s` = wall time from interpreter start), plus `--set NAME=VALUE`, which sets a module constant, plus Stack. Summary: `python3 scripts/time_table.py OUT REF`. Every value of every run is in the run's JSON in `runs/ret/<batch>/`.

## 1. Where the time goes (scripts/hold_profile.py, PickPlaceCan, seed 0, 1000 env.steps, 840 timed hold steps, single runs; counts are deterministic, times are single-run)
| export / setting | step2 ms per env.step | Newton iterations per substep (all islands) | 3 parked objects: iterations / line-search evaluations per island per substep | held can's island: iterations / evaluations | file |
|---|---|---|---|---|---|
| A | 0.694 | 9.02 | 2.47 / 12.7 | 1.0 / 2.0 (73 % of substeps), 3.2 / 11.0 (rest) | runs/ret/prof/pp_isl_A.json |
| F (impratio 3e3) | 1.141 | 14.88 | 3.88 / 50.7 | 3.0-3.5 / 14.5-16.0 | pp_isl_F.json |
| F, GRASP_IMPRATIO 100 | 0.915 | 10.82 | 2.56 / 20.4 | 3.0-3.3 / 9.5-13.0 | imp_100.json |
| F, 300 | 0.947 | 11.32 | 2.74 / 23.3 | 3.09 / 11.4 | sweep_1.json |
| F, 1e3 | 1.071 | 13.64 | 3.49 / 38.5 | 2.5-3.3 / 9-12 | sweep_2.json |
| F, 1e4 | 1.398 | 16.67 | 4.39 / 57.5 | 3.51 / 26.7 | sweep_3.json |
| A, parked objects without contacts (experiment) | 0.454 | 1.62 | (no contacts) | as A | z_A___no_parked_.json |
| F, parked objects without contacts (experiment) | 0.658 | 3.24 | (no contacts) | 3.0-3.5 / 14.2-16.1 | z_F___no_parked_.json |

- In single-object PickPlace, `clear_objects` puts the three unused objects at (10, 10, 10). They start overlapping at the same point, fall onto the floor, scatter to y = 8.5-18 m, and keep making contacts for the whole episode. They never settle: at steps 99-399, angular speeds of 0.004-0.26 rad/s at a constant position (scripts/parked_motion.py on export A, runs/ret/parked_motion_A.txt). The same happens when they are parked 1 m apart (spread_A/F.json: 2.22 / 2.85 iterations), or placed at rest on the floor (rest_A/F.json: 2.03 / 2.82 iterations, 9.1 / 42.2 evaluations).
- As is, these contacts take a third of step2 (0.694 vs 0.454 ms). With the raised impratio, their line search takes 4× more evaluations. That is more than half of the fix's extra step2 time in PickPlaceCan (+0.447 ms, of which +0.204 ms remains without them).
- Objects that rest normally cost nothing extra with the raised impratio: Stack's second cube on the table takes 1.0 iteration / 2.0 evaluations as is and fixed (y_A/F___env_Stack_.json); PickPlace with all four objects in the bin (single_object_mode 0), 1.0-1.5 iterations (pp0_A/F.json).
- Solver options do not reduce it: ls_tolerance 1 (x_F___opt_ls_tolerance_1_.json: 50.3 evaluations), tolerance 1e-7 / 1e-6 / 1e-10 (sweep_6 / sweep_5 / x_F___opt_tolerance_1e_10_.json: 50.0 / 59.8 / 56.1).

## 2. A smaller GRASP_IMPRATIO does not fit (runs/ret/t1, PickPlaceCan 1000 steps, 10 interleaved repetitions; t1_table.md)
| config | process_s median (quartiles) | vs A | paired | hold_s vs A | hold rotation ° |
|---|---|---|---|---|---|
| A | 9.288 (9.200-9.390) | | | | 6.63 |
| impratio 3e3 (F) | 9.861 (9.779-10.338) | +6.2 % | +6.0 % | +9.8 % | 0.90 |
| impratio 1e3 | 10.099 (9.814-10.412) | +8.7 % | +8.1 % | +10.3 % | 0.63 |
| impratio 300 | 9.822 (9.744-10.400) | +5.8 % | +5.9 % | +7.4 % | 0.06 |

This reproduces the Reviewer's +6.3 % for 3e3. Lowering the value does not bring it under +5 %: the parked objects' and the held object's solves get more expensive with any raise (section 1).

## 3. Final fix (FP) vs as is (A), default horizons
| environment (all at the default horizon, 1000 steps, except Door) | fix active? | clear_objects used? | n per side | A process_s median (quartiles) | FP process_s median (quartiles) | FP vs A medians | paired median | hold_s FP vs A | peak RSS FP vs A | hold rotation ° A -> FP | batch |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PickPlaceCan | yes (held from step ~90) | yes | 15 | 9.542 (9.238-9.814) | 9.591 (9.360-9.791) | **+0.5 %** | +0.8 % | -0.3 % | +0.2 % | 6.63 -> 0.90 | t3 |
| PickPlaceMilk | yes | yes | 15 | 9.520 (9.310-9.976) | 9.739 (9.154-9.832) | **+2.3 %** | -2.2 % | +0.0 % | -0.2 % | 21.21 -> 0.72 | t3 |
| Lift, grasp 1 cm off centre | yes | no | 10 | 8.310 (8.033-8.722) | 8.310 (8.196-8.805) | **+0.0 %** | +1.9 % | +1.6 % | +0.3 % | 41.46 -> 0.05 | t4 |
| Stack, grasp 1 cm off centre | yes | no | 10 | 8.794 (8.592-9.340) | 8.728 (8.658-8.821) | **-0.7 %** | -0.2 % | -3.1 % | -0.1 % | 8.77 -> 2.75 | t5 |
| NutAssemblyRound (scripted grasp fails on both: fix inactive) | no | yes | 10 | 9.482 (9.127-9.717) | 9.210 (9.051-9.371) | **-2.9 %** | -2.3 % | -1.7 % | +1.7 % | 13.47 -> 13.47 | t4 |
| Door, random actions, 500 steps (fix inactive; identical state hash 463ab79a on both) | no | no | 10 | 4.918 (4.841-5.290) | 4.969 (4.828-5.161) | **+1.0 %** | -0.4 % | | +1.9 % | | t4 |
| the scene (run.py wall_s, seeds 0-9 × 3) | yes | no | 30 | 3.560 (3.473-3.638) | 3.585 (3.522-3.745) | **+0.7 %** | +0.7 % | | -1.1 % | key measurement below | scene |

**20 runs per side (batch t6, the Reviewer's minimum), environments where the fix is active.** One batch; every repetition runs all 8 configs in this order:
```
F=pjl/fixes/cube_lifting-F01; EFP=<tmp>/robosuite-5ce6643f3092-pinned-6e285116fb5e8dd7
P="--env PickPlaceCan --steps 1000"; M="--env PickPlaceMilk --steps 1000"; L="--env Lift --steps 1000 --offset 0.01"; S="--env Stack --steps 1000 --offset 0.01"
$F/scripts/time_settings.sh $F/runs/ret/t6 20 "A A $P" "FP $EFP $P" "mA A $M" "mFP $EFP $M" "lA A $L" "lFP $EFP $L" "sA A $S" "sFP $EFP $S"
python3 $F/scripts/time_table.py $F/runs/ret/t6 A mA:mFP lA:lFP sA:sFP   # -> runs/ret/t6_table.md
```
No failures. Each config gives 1 state hash over its 20 runs.

| environment | A process_s median (quartiles) | FP process_s median (quartiles) | FP vs A medians | paired median | hold_s FP vs A (medians / paired) | peak RSS FP vs A | hold rotation ° A -> FP |
|---|---|---|---|---|---|---|---|
| PickPlaceCan | 9.431 (9.293-9.836) | 9.416 (9.195-9.838) | **-0.2 %** | +0.6 % | +0.3 % / +0.3 % | -0.1 % | 6.63 -> 0.90 |
| PickPlaceMilk | 9.583 (9.216-9.841) | 9.213 (8.948-9.504) | **-3.9 %** | -2.8 % | -1.2 % / -1.7 % | +0.0 % | 21.21 -> 0.72 |
| Lift, grasp 1 cm off centre | 8.367 (8.184-8.733) | 8.380 (8.229-8.668) | **+0.2 %** | +0.2 % | -0.3 % / +0.8 % | -0.1 % | 41.46 -> 0.05 |
| Stack, grasp 1 cm off centre | 8.876 (8.732-9.163) | 8.771 (8.688-8.863) | **-1.2 %** | -1.0 % | -1.2 % / -1.0 % | +0.3 % | 8.77 -> 2.75 |

These agree with the smaller batches above (t3, t4, t5). Every final-fix median and paired median, process_s and hold_s, is within +1 % at n = 20.

Scene: `$PY pjl/run.py --no-log --seed s --out .../scene/s{s}_r{r}_{A,F} --base pjl/cases/cube_lifting-R01/base.diff [--diff pjl/fixes/cube_lifting-F01/fix.diff]`, A then F per seed. Values: runs/ret/scene/values.json. Sums over the 30 runs: 108.64 -> 111.69 s (+2.8 %, dominated by single slow runs on both sides). All A runs match the baseline.

Decomposition in PickPlaceCan (t3, n = 15 each): F (impratio only) +9.3 % (paired +12.6 %); P (clear_objects only) -2.7 % (paired -3.4 %); FP vs P (the impratio part's own cost once parked objects make no contacts) +3.3 % (paired +4.0 %); FP vs A +0.5 % (paired +0.8 %).

Noise: same-side quartile spreads are 1-6 % of the median (table). Every final-fix median and paired median is within +5 % with that margin. The largest is PickPlaceMilk at +2.3 % medians, whose paired median is -2.2 %.

Lift: FP has the same trajectory as F (Lift grasp state hash 0ae6f9ec in t2 with F and in t4 with FP). The clear_objects part is not reached in Lift, Stack or the scene (scene state hash 5f4a2a3f on both, seed 1).
