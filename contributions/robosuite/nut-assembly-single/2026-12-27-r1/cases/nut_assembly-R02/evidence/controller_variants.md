# Controller probes for nut_assembly-R02 (C01: Panda finger joint damping/armature/frictionloss)

All probes leave the simulator and `cases/nut_assembly/run.py` unchanged. For each variant a copy of
`cases/nut_assembly/run.py` was placed under `runs/variants/<name>/run.py`, only the named
scene-controller setting was changed there, and runs were made with:

```bash
CASE=pjl/cases/nut_assembly-R02
python3 sim/tools/run.py --seed <S> --out $CASE/runs/variants/<name>/<label> \
  --base $CASE/base.diff [--diff $CASE/demo.diff] --no-log --case-dir $CASE/runs/variants/<name>
```

Default scene controller: `XY_OFFSET = (-0.004, 0.0)`; lowering (`_lower`) decrements `z_desc` by
0.008 m per control step with `max_lin=0.015`. Default simulator as-is succeeds on all tested seeds.
`demo.diff` = `finger_dyn_menagerie` (finger_joint1/2 damping 100->1, armature 1.0->0.1,
frictionloss 1.0->0).

## Middle-third flip test (seeds 20-39, default controller)

`python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless pjl/scout/runs/r02/pushes/finger_dyn_harmless_up.diff --harmless pjl/scout/runs/r02/pushes/finger_dyn_harmless_down.diff --seeds 20-39`
printed: `5 of 20 results change (5 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips`.
Flipped seeds: 27, 29, 32, 33, 36 (all RoundNut except 33, SquareNut).

## Controller variants

| variant (only scene code changed) | seeds | as-is success | corrected success | result |
|---|---|---|---|---|
| default (`XY_OFFSET` -0.004) | middle 20-39 | 20/20 | 15/20 | 5 flips: 27,29,32,33,36 |
| `XY_OFFSET` -0.002 | flipped seeds of middle third: 27,29,32,33,36 | 5/5 | 4/5 (only 36 fails) | 4 of 5 flips rescued |
| `XY_OFFSET` -0.002 | flipped seeds of first third: 1,2,3,4,6 | 5/5 | 2/5 (3,6 succeed; 1,2,4 fail) | only 2 of 5 flips rescued |
| `XY_OFFSET` 0.0 | 27,29,32,33,36 | 5/5 | 3/5 (27,29,33 succeed; 32,36 fail) | 3 of 5 rescued |
| `XY_OFFSET` -0.008 | 27,29,32,33,36 | 5/5 | 0/5 | none rescued |
| slow lowering, `XY_OFFSET` -0.004 (`z_desc` step 0.008->0.004 m/step, `max_lin` 0.015->0.008) | middle 20-39 | 20/20 | 18/20 (fails 35,39) | rescues 27,29,32,33,36; breaks 35,39 |
| slow lowering, `XY_OFFSET` -0.002 (same speed change) | middle 20-39 | 20/20 | 18/20 (fails 35,39) | same: rescues the 5 flips, breaks 2 other seeds |
| `XY_OFFSET` -0.001 / -0.0025 / -0.003 (seed 36 only) | 36 | - | 0/3 (36 fails) | seed 36 also rescued by slow lowering |

All run outputs are `runs/variants/<variant>/{as_is,corrected}_s<seed>/run.json`; the default
middle-third logs are `runs/as_is/` and `runs/corrected/` (seed 27), `runs/s36_*` (seed 36), and
the per-seed default results are in `runs/flips/flips.md`.

## Mechanism in the default corrected runs (measured on logged state)

- Seed 27 (RoundNut, logged; `evidence/measurements.json`): as-is and corrected both catch the peg
  rim during lowering: nut centre z is 0.924 m at t=8.0 s and 0.924-0.931 m at t=10.0 s (peg top
  0.95 m, table seat 0.830 m). As-is release at t~10.4 s drops the nut through the hole (final
  z=0.8300 m, tilt 0.0 deg). Corrected release pushes it up onto the rim (z peaks 0.967 m at
  t=10.8 s) and it stays tilted on top: final z=0.9506 m, tilt 20.79 deg, xy error 0.0295 m, success 0.
- Seed 36 (RoundNut, logged): as-is is also stuck at z=0.924 m from t=7.5 to 9.0 s and only drops
  through after release; corrected stays stuck, is kicked up to z=0.9565 m at t=10.0 s and ends at
  z=0.9495 m, tilt 22.86 deg, xy error 0.0312 m, success 0.
- Finger oscillation during carry (t=4.0-6.5 s, logged): as-is finger joint qpos range is 0.12 mm
  (seed 27) and 0.20 mm (seed 36); corrected is 10.39 mm (seed 27) and 15.01 mm (seed 36).
  The Menagerie joint values (damping 1, armature 0.1) are paired in Menagerie with a tendon
  actuator of kp=100 and velocity damping 10, not robosuite's two independent position servos of
  kp=1000 with no velocity damping; with the corrected joint values the isolated servo damping
  ratio is zeta = 1/(2 sqrt(1000*(0.11+0.1))) = 0.035 (as-is: 100/(2 sqrt(1000*(0.11+1.0))) = 1.50).
- Insertion clearance from SCENE.md (not included) geometry: SquareNut per-side clearance (45.5-32)/2 = 6.75 mm,
  RoundNut radial clearance (62.4-40)/2 = 11.2 mm; the controller's fixed `XY_OFFSET=(-0.004,0)`
  uses 4 mm of that, leaving 2.75 mm (square) and 7.2 mm (round) for tracking error before the
  nut rides the peg rim.
