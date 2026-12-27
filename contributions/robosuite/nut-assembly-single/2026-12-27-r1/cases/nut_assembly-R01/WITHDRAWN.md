an artifact of this scene's controller, not the simulator: changing only the scene controller's fixed target offset (-4 mm -> -2 mm for SquareNut, or -4 mm -> -8 mm for RoundNut) makes every corrected middle-third seed succeed while the as-is runs still succeed, so the required alternative "an artifact of this scene's controller rather than the simulator" is not refuted.

## What is real and what is not

The parameter is genuinely unphysical: `square-nut.xml` and `round-nut.xml` give every geom
`density="100"` kg/m3 (square 0.01580675 kg, round 0.01940675 kg in the compiled model) while the
XML materials are named brass (`bmetal`) and steel (`smetal`). Brass is 8.4-8.73 g/cm3 and mild
steel 7.85 g/cm3 [S1,S2], so the solid masses are about 1.1-1.5 kg (exact union values below).
But the candidate's qualification, that correcting this changes the episode result because of the
simulator bug, is not established: the flip on the default scene comes from the scene controller's
fixed `XY_OFFSET = (-0.004, 0.0)` insertion target plus its load-dependent tracking error, which
leaves the nut on the peg rim. A 2 mm or 4 mm change of that scene-only target restores seating of
the corrected heavy nuts on all 10 middle-third seeds while the as-is (light) runs still succeed.
The alternative explanation therefore holds, so this is withdrawn instead of a case.

## What was tested (commands, evidence files)

- `demo.diff` settled on seeds 0-4 (first third):
  `python3 pjl/flip.py --out pjl/cases/nut_assembly-R01/runs/settle_first_third --seeds 0-4 --base pjl/cases/nut_assembly-R01/base.diff --push density_real=pjl/cases/nut_assembly-R01/runs/diffs/density_real.diff --push union_density=pjl/cases/nut_assembly-R01/runs/diffs/union_density.diff --push inertial_union=pjl/cases/nut_assembly-R01/runs/diffs/inertial_union.diff`
  -> all three corrections flip 5/5 (success -> failure), `runs/settle_first_third/pushes.md`.
  `casedir/demo.diff` is `density_real` (square 100 -> 8500, round 100 -> 7850 kg/m3), regenerated
  from `runs/sim` against `pjl-base`.
- Middle-third flip test:
  `python3 pjl/flip.py --out pjl/cases/nut_assembly-R01/runs/flips --base pjl/cases/nut_assembly-R01/base.diff --fix pjl/cases/nut_assembly-R01/demo.diff --harmless pjl/cases/nut_assembly-R01/runs/harmless/density_105.diff --harmless pjl/cases/nut_assembly-R01/runs/harmless/density_95.diff --seeds 20-39`
  -> `10 of 10 results change (10 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips`
  (it stopped after seeds 20-29; `runs/flips/flips.md`). Seeds 20,21,22,23,28 are SquareNut;
  24,25,26,27,29 are RoundNut.
- Logged as-is and corrected runs, seed 20 (`runs/as_is/`, `runs/corrected/`,
  `runs/as_is/metrics.json`, `runs/corrected/metrics.json`):
  mass 0.01580675 -> 1.34357375 kg; success 1 -> 0; final z 0.8301 -> 0.9378 m; tilt 0.145 ->
  52.815 deg; max nut-peg normal 21.24 -> 404.96 N. Energy check (`runs/analyze_case.py`):
  nut-only E before/after table impact 0.13801/0.13759 J (as-is) and 11.7306/11.7161 J (corrected);
  impact speed -1.0792/-1.0789 m/s, maximum upward bounce speed 0.1475/0.1243 m/s: dissipative
  contact, no energy is created by the density correction.
- Controller probes (only a copy of the scene code changed; full table and commands in
  `evidence/controller_variants.md`; run outputs in `runs/variants/<name>/*/run.json`):
  - `XY_OFFSET` -0.004 -> -0.002 (`runs/variants/xy0.002/`): SquareNut seeds 20,21,22,23,28
    as-is 5/5 success and corrected 5/5 success (0 flips). RoundNut seeds 24,25,26,27,29 still
    fail corrected.
  - `XY_OFFSET` -0.004 -> -0.008 (`runs/variants/xy0.008/`): RoundNut seeds 24,25,26,27,29
    as-is 5/5 success and corrected 5/5 success (0 flips). SquareNut seed 20 still fails corrected
    (hole clearance 6.75 mm).
  - `XY_OFFSET` -0.004 -> 0 with kp 10 (`runs/variants/xy0_kp10/`): corrected RoundNut seeds
    25,26,27,29 succeed; as-is 24,25 fail; outcome is strongly controller-dependent.
  - PI integral term with anti-windup (`runs/variants/pi/`): corrected seeds 20,24,25,26,27,29
    still fail; as-is seeds 24,25 succeed.
  - Gripper forcerange +-20 -> +-70 N (`density_grip70.diff`, `runs/variants/grip70/`):
    SquareNut seed 20 corrected succeeds (as-is succeeds); RoundNut seed 24 corrected still fails.
  - RoundNut seed 24 corrected log (`runs/corrected_s24/metrics.json`): nut centre 12.3 mm from
    peg2 (radial clearance 11.2 mm), nut-peg normal up to 1270 N, and the gripper finger body
    `gripper0_right_finger1_collision` contacts peg2 near its top with up to 436.5 N at t=14.128 s.
    The failing path is the scripted grasp/lowering path hitting the peg; the carried pad vertical
    force is 13.12 N, matching the corrected weight 13.18 N, so the arm lifts the load fine.
- Volume/overlap check (`$PY pjl/cases/nut_assembly-R01/runs/union_props.py
  sim/robosuite/robosuite/models/assets/objects pjl/cases/nut_assembly-R01/runs/union_props.json`):
  square box-sum vs true union 1.580675e-4 vs 1.342012e-4 m3 (ratio 1.178; mass at 8500
  kg/m3 1.3436 vs 1.1407 kg); round 1.940675e-4 vs 1.466221e-4 m3 (ratio 1.324; mass at 7850
  kg/m3 1.5234 vs 1.1510 kg). The Scout's union estimate (1.437875e-4 / 1.520920e-4) omitted the
  handle overlap on the square nut and approximated the round nut ring as an annulus. Correcting
  the overlap (`union_density.diff`: 7216.6/5930.8 kg/m3; `inertial_union.diff`: explicit
  `<inertial>`) still flips 5/5 on seeds 0-4.

## Sources

- S1 | https://en.wikipedia.org/wiki/Brass | Properties section: "The density of brass is 8.4 to
  8.73 g/cm3" | brass density 8.4-8.73 g/cm3 (8500 kg/m3 used for the square nut).
- S2 | https://en.wikipedia.org/wiki/Carbon_steel | Mild or low-carbon steel section: "The density
  of mild steel is approximately 7.85 g/cm3 (7,850 kg/m3)" | steel density 7850 kg/m3 (round nut).
- Saved Scout web notes: `pjl/scout/runs/r01/SOURCES.md` (GitHub issue search of
  ARISE-Initiative/robosuite for nut density returned no issue/PR; PRs 878/881/888 concern other
  Panda/nut parameters).

## Which explanation holds

The unphysical density is a real wrong-parameter defect, but on this scene the episode flips are
caused by the scripted controller's insertion target margin and arm-payload tracking error, not by
an intrinsic inability of a brass/steel nut to be seated. Under two small scene-only controller
offset changes, every corrected middle-third seed succeeds and every as-is seed still succeeds, so
the alternative "an artifact of this scene's controller rather than the simulator" is not refuted.
Recorded here as withdrawn rather than a case.
