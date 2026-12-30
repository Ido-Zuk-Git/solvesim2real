# Fix review fasten_screws-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Automatic, no task or object name: only movable and fixed objects with an authored SDF resolution above 256, among the benchmark's assets the nuts and bolts. The conveyor task runs again; conveyor and insert_tubes (my choice) are bit-identical to stock. The threshold is right: resolution 512 also lets free nuts through. | runs/review/gen2/results.txt, bench.txt; fix.md `## generality` |
| F2 | yes | Two finished `cost.py` verdicts, both `pass`, nothing `open`: fasten_screws and plug_in_charger +0.5 % (-0.3 to +4.6 %), 4 environments +3.1 % (+1.6 to +4.6 %; first round +16.3 %, fail). Close to the limit there; more than 4 environments were not timed. A smaller count holds less: 32, 48 and 64 iterations let 5, 1 and 0 of 96 pushed nuts through. | runs/review/cost_r3_one/cost.md, cost_r2_multi/cost.md, itbench.txt |
| F3 | yes | Both causes are set where RoboDojo builds and steps its objects. The Corrector's engine kernel change had no effect (I read its patch and numbers, did not rebuild it); asset values alone would be on all the time. PhysX stays on the GPU, as the human asked. | fix.md `## level`, evidence/engine_E1.patch |
| F4 | yes | Key nut sinks 6.88 mm as is, 0.00 mm fixed. On my five layouts (45-49) slips 41 -> 3 and nuts counted as fastened 12 -> 2. Real screwing succeeds on 8 of 8 seeds and in the whole three-nut task on 2 of 2. No PhysX errors. Some slips remain (see notes). | runs/review/f2/, notes.md; evidence/key.mp4 |
| F5 | yes | Simpler than the first round (tilt rule and 32 level gone); mass scale and push iterations each have a measured need. Tool reach (50 mm) was chosen from sizes, not varied. | evidence/tradeoff.md, mass_bench.txt; runs/review/itbench.txt |

## outcome
approve
returned before: yes

## points
1. The conveyor tasks must run (`DynamicObject` has no `has_fine_sdf`), bit-identical with and without the fix, and `## generality` must name the object classes. | answered: `match_and_pick_from_conveyor` with the new fix gives the stock hash 9613e0f60a0cc722 in my run; classes named. `pick_from_conveyor_by_image` was run by the Corrector only
2. Run time: reduce the cost or narrow the high counts, with a finished `cost.py` verdict including the dear layouts and several environments, no environment `fail`. | answered: redesigned; my own verdicts pass for 1 and for 4 environments, on layouts 42-49, 30, 31 (47 among them); layouts 3 and 4 were timed by the Corrector (+5.7/-1.4 and +1.1/+1.3 %)
3. The texts must follow the measurements: cost of fasten_screws itself and with several environments; slips of tilted nuts without a hard push; nuts still counted as fastened. | answered: all stated in `## cost`, `## correctness` and the PR text

Notes for the human before `SEND` (none changes an answer):
- **Some slips remain.** On my layouts 45-49 there are 3. One nut was UPRIGHT (layout 47, tilt 0.3 deg, 5.4 mm under a 698 N shove); the PR's known limits name only tilted nuts, so "a hard shove on a tilted nut" should read "a hard shove on a nut, tilted or upright". Two nuts there are still counted as fastened.
- **Screwing takes longer than as shipped on some seeds.** Seeds 1 and 12 need 9 turns instead of 6 (677 instead of 527 control steps), and the three-nut task 1674 and 1685 instead of 1424 and 1085 of the 1900 steps allowed. This is the correction: as shipped the first turn skips 2.6 mm; with the fix it goes 0.25 mm down and the total is 9 turns, as on the CPU reference (0.27 mm, 9 turns). The PR text quotes only seeds 34 and 35, which show little of it.
- **One seed is dear.** Seed 3 of the scripted controller costs +9.7 % in my run, as in the Corrector's (+5.7 and +9.8 %). My other three seeds are between -1.0 and +0.5 %.
- **In a long run with 4 environments** the cost without start-up is about +6 % per control step (the Corrector's measurement, stated in the PR text); the `pass` includes start-up.

## checks_run
```bash
# R=pjl/fixes/fasten_screws-F01/runs/review; all runs on the GPU; no PhysX error in any run used. First-round checks: $R/fix_review.round1.md
git -C pjl/fixes/runs/upstream diff c178b386181a pjl/fasten_screws-F01   # = fix.diff = current.diff (index lines aside); commit 1990c0f
sim/tools/upstream   # not moved
python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/fasten_screws-F01 --against c178b386181aba4caeed02c4b64d7df7d8401a38 --py $PY   # "no tests ran" on both sides: RoboDojo has no tests (so no --sample, --new)
ruff 0.11.7 check, format --check on the 6 changed files   # pass
$R/phys2_q.sh   # layout 8 with --diff fix.diff and with --base current.diff: same hash 0ab5a2b0, key nut 6.88 -> 0.00 mm; layouts 45-49: slips 41 -> 3, fastened 12 -> 2; own controller seeds 1 3 7 12 16 21 25 28: 8/8 succeed, 8-9 turns; conveyor 9613e0f6 and insert_tubes d6315615 = stock
$R/nuts3_q.sh   # --nuts 3 with the fix, seeds 0 and 2: success after 1674 and 1685 steps (the as-is runs were stopped by me; the as-is steps are SCENE.md (not included)'s)
scripts/own_cmp.py, turns.py   # first turn 2.62 mm as shipped, 0.25 mm fixed, 0.27 mm on the CPU reference
frames of evidence/key.mp4 ($R/frames2)   # made with this fix: the released nut falls as is and stays with the fix
$R/cost_r2.sh multi   # alone; pass: +3.1 % (98 % interval +1.6 to +4.6 %), 4 environments, 10 pairs
$R/cost_r2.sh one   # cut off after 2 pairs per environment when the machine went off; not used, its saved pairs no longer matched cost.py's key
$R/cost_r3.sh one   # the same call from the start, alone, with a warm-up pair after the reboot; pass: +0.5 % (98 % interval -0.3 to +4.6 %), 36 runs: replay +0.5 % (-3.6 to +4.0, 10 pairs), own controller +0.1 % (-1.0 to +9.7, 4 pairs), plug_in_charger +0.2 % (4 pairs)
$R/it32_q.sh; slip_table.py   # 32 instead of 64 iterations, layouts 8, 45-49: 5 slips and 4 fastened against 5 and 3: the replays do not separate them
$R/itbench_q.sh   # 250 g nuts pushed abruptly with 40-320 N: 5, 1, 0 of 96 pass at 32, 48, 64 iterations (the seed does not change this bench: one measurement)
```
