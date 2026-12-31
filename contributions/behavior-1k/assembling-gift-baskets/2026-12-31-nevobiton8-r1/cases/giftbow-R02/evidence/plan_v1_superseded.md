# Plan, written 2026-12-31T19:32:50Z, before any run of seeds 12-23 with an inertia change
- **Correction (frozen):** `demo.diff` = the Scout's `refl625.diff`, byte for byte (sha256 aa2a37147b68bf97...): 6.25 kg on each finger joint.
- **Value.** `estimate:` The G1's motor and transmission are not published. Basis: inertia per finger = J n^2 / 2, J = output-side inertia of the motor,
  n = motor angle per finger travel, one motor for two fingers.
  J = 1.68e-3 kg m2, bench-measured by i2rt on one DM4310-class motor (motor_params.yml, commit 8ab8d6f4cb74); Damiao's table gives 1.8e-5 x 10^2 = 1.8e-3.
  n for the G1 is unknown: 50 rad/m gives 2.1 kg, 83 rad/m (0.25 m/s at the motor's 200 rpm) 5.8 kg, 100 rad/m 8.4 kg; i2rt's own gripper has 138.3 rad/m, 16.1 kg.
  6.25 kg lies inside this range. It was chosen by the Scout before any full-episode result and is not changed here.
- **Control: finger force limit +5 % and -5 %** (105 N, 95 N), not inertia +-5 %. Reason: a control must be a small change to the scene AS IS. The inertia as is
  is 0, so 5.94 and 6.56 kg both contain the whole correction; they measure whether the correction is robust, not how easily the scene flips.
  The force limit moves the same physical quantity, the squeeze.
- **Known already, and in favour of the candidate:** round 01 ran as is and these two controls on seeds 12-23: 0 of 24 flip. With seeds 0-11: 1 of 48.
  So the outcome depends only on the correction's flips: 3 of 12 on the unused seeds give `flips`; pooled, 4 of 24 (p = 0.040) do, 3 of 24 (p = 0.105) do not.
- **Rule.** First seeds 12-23 alone, then pooled 0-23, same diffs. If neither line says `flips`: withdraw as minor. No other value, control or seed is
  tried to change the verdict.
- **Reported whatever it says:** the Scout's first analysis (inertia +-5 %, seeds 0-11: `does not flip`, 7 of 24) and second (force +-5 %: `unclear`, 3 of 12 against 1 of 24).
- **Secondary, no verdict:** the 162 recorded bow grasps; if a case goes on, inertia +-5 %, 2.25 and 9 kg on 12-23.
