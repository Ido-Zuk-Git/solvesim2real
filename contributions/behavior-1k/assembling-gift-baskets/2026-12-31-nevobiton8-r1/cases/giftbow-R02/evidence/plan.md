# Plan, version 2, written 2026-12-31T19:38:35Z, before any run of seeds 12-23 with either correction
Version 1 (`plan_v1_superseded.md`) froze the Scout's 6.25 kg finger inertia. Its flip test was queued behind another job and stopped before a run with the
correction started. It is replaced because the cause turned out to be another one:
- A resting object is squeezed with the full drive force whatever the finger's inertia, so inertia cannot be the reason for a weak squeeze. The dependence is
  not even monotone: 0 kg 32 N, 0.1 kg 6 N, 1 kg 30 N, 2.25 kg 100 N on the cookie (`runs/sweep3.jsonl`).
- PhysX solves a joint in the order drive, position limit, SPEED LIMIT, contact with fixed things; contact with movable things comes first in the next pass. The
  manual says so and names the option that puts contact and then the speed limit last, for grippers. With that option alone, no inertia added, the cookie gets 83 N
  and the cheeses 91 to 98 N on seeds 1, 3, 9 (`runs/sweep4.jsonl`, first 2.4 s of seeds 0-11). Held at 2.4 s: 3 of 12 differ from as is (0, 2, 10).
- **Correction (frozen):** `demo.diff` (sha256 6d6dbe73105eb2e2...): solveArticulationContactLast = true. It has no value to choose. It was chosen for the cause and
  after the grasps of seeds 0-11 were seen, so seeds 0-11 favour it; no full episode has been run with it.
- **Control: finger force limit +5 % and -5 %** (105 N, 95 N). A control must be a small change to the scene as is, and it moves the same quantity, the squeeze.
- **Known already, and in favour of the candidate:** round 01 ran as is and these controls on seeds 12-23: 0 of 24 flip; with 0-11, 1 of 48. So 3 of 12 on the
  unused seeds give `flips` (p = 0.031); pooled, 4 of 24 (p = 0.040) do and 3 of 24 (p = 0.105) do not.
- **Rule.** Seeds 12-23 alone first, then pooled 0-23. If neither line says `flips`: withdraw as minor. No other correction, control or seed is tried to change it.
- **Reported whatever it says:** the Scout's two analyses of the inertia on seeds 0-11: controls +-5 % inertia, `does not flip` (3 of 12 against 7 of 24); controls
  +-5 % force, `unclear` (3 of 12 against 1 of 24). The inertia is not run on seeds 12-23.
- **Secondary, no verdict:** the 162 recorded bow grasps.
