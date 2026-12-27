# Controller probes for nut_assembly-R01

All probes leave the simulator and `cases/nut_assembly/run.py` unchanged. For each variant, a copy of
`cases/nut_assembly/run.py` was placed in `runs/variants/<name>/run.py`, only the named scene-controller
setting was changed there, and the run was made with:

```bash
CASE=pjl/cases/nut_assembly-R01
python3 sim/tools/run.py --seed <S> --out $CASE/runs/variants/<name>/<label> \
  --base $CASE/base.diff [--diff $CASE/demo.diff] --no-log --case-dir $CASE/runs/variants/<name>
```

Default scene: `XY_OFFSET = (-0.004, 0.0)`, outer PD `kp = 2.0`, `tau = 0.25`; simulator unchanged.
`demo.diff` changes only the nut geom densities: square 100 -> 8500 kg/m3, round 100 -> 7850 kg/m3.

## Middle-third seeds 20-29 (default scene)

`python3 pjl/flip.py --out $CASE/runs/flips --base $CASE/base.diff --fix $CASE/demo.diff --harmless $CASE/runs/harmless/density_105.diff --harmless $CASE/runs/harmless/density_95.diff --seeds 20-39`
printed: `10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips`
(stopped after seeds 20-29; `runs/flips/flips.md`). All 5 SquareNut (20,21,22,23,28) and 5 RoundNut
(24,25,26,27,29) seeds flip success -> failure.

## Controller variants

| variant (only scene code changed) | as-is success | corrected success | result |
|---|---|---|---|
| default (XY_OFFSET -0.004, kp 2) | 10/10 seeds 20-29 | 0/10 seeds 20-29 | 10/10 flips |
| XY_OFFSET -0.002 | SquareNut 20,21,22,23,28: 5/5 | SquareNut 20,21,22,23,28: 5/5 | SquareNut flips 0/5; RoundNut still 0/5 |
| XY_OFFSET -0.008 | RoundNut 24,25,26,27,29: 5/5 | RoundNut 24,25,26,27,29: 5/5 | RoundNut flips 0/5; SquareNut seed20 still fails |
| PI integral term, no offset change | RoundNut 24,25: 2/2 | seeded tested 20,24,25,26,27,29: 0/6 | corrected still fails |
| kp 10 | seed20: failure | seed20: success | outcome changes both ways; not a rescue |
| XY_OFFSET 0 + kp 10 | seed24,25: failure | seed25,26,27,29: success, seed20,24: failure | controller-dependent; not a clean rescue |
| gripper forcerange +-20 -> +-70 N (`pjl/scout/runs/r01/pushes2/density_grip70.diff`, as-is `grip_force_70.diff`) | seed20: success | seed20: success; seed24: failure | SquareNut seed20 rescued, RoundNut seed24 not |

Data files: `runs/variants/<name>/*/run.json` (all metric values in `scene_metrics`).

## Mechanism in the default corrected runs

- Seed 20 (SquareNut, logged, `runs/corrected/metrics.json`, `runs/as_is/metrics.json`):
  as-is mass 0.01580675 kg -> corrected 1.34357375 kg; success 1 -> 0; final z 0.8301 -> 0.9378 m;
  tilt 0.145 -> 52.815 deg; max nut-peg normal 21.24 -> 404.96 N; nut-table contact ends by t=3.25 s
  in corrected (never returns to table after release). During lowering the corrected nut centre sits
  ~8 mm left of peg1 (hole half-width minus peg half-width = 6.75 mm clearance, target offset -4 mm
  plus ~2-3 mm load-induced tracking error); after release it wedges on the peg.
- Seed 24 (RoundNut, logged, `runs/corrected_s24/metrics.json`): corrected mass 1.52343 kg, success 0,
  z 0.9302 m, tilt 4.68 deg, nut centre 12.3 mm from peg2 center (radial hole clearance 11.2 mm),
  nut-peg normal max 1270 N. The gripper finger body also contacts peg2 near its top
  (`gripper0_right_finger1_collision`, geom 15, max 436.5 N at t=14.128 s), so the failing path is
  the scripted grasp/lowering path hitting the peg, not a dead weight the arm cannot lift
  (pad vertical force while carried is 13.12 N = corrected weight 13.18 N, t=7.5-10 s).

## Volume/overlap check (`runs/union_props.py`, `runs/union_props.json`)

- Square nut box-sum volume 1.580675e-4 m3, true union 1.342012e-4 m3, ratio 1.178; mass at 8500:
  1.3436 kg (box sum) vs 1.1407 kg (union).
- Round nut box-sum 1.940675e-4 m3, true union 1.466221e-4 m3, ratio 1.324; mass at 7850:
  1.5234 kg (box sum) vs 1.1510 kg (union).
- First-third seeds 0-4: `density_real`, `union_density` (7216.6/5930.8 kg/m3) and `inertial_union`
  (explicit `<inertial>` of the solid union) each flip 5/5 (`runs/settle_first_third/pushes.json`).
  So the overlap modeling error does not change which side of the flip the seeds land on.

## Energy/contact sanity

Initial drop of seed 20 (nut only, no contact with gripper):
as-is E before/after table impact 0.13801 / 0.13759 J, impact vertical speed -1.0792 m/s, max upward
speed after impact 0.1475 m/s; corrected 11.7306 / 11.7161 J, -1.0789 m/s, 0.1243 m/s. Contact is
dissipative, no energy is returned. The flip is not from contact energy gain or an error in the
density edit.
