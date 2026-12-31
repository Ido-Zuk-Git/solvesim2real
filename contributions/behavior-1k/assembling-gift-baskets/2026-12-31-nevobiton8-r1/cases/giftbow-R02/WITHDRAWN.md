minor: 0 of 12 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 24: does not flip

(Unused seeds 12-23. Pooled with 0-11, which favour the correction: `3 of 24 results change (2 success to failure, 1 failure to success); a harmless change flips 1 of 48: unclear`)

# What is wrong
The defect is real, but it is not the candidate's. As is, a finger told to push with up to 100 N squeezes the cookie with 32 N and the cheeses with 33 to 55 N.
The cause is not the missing motor inertia. It is the order in which the engine solves a joint: the finger's speed limit (0.25 m/s) cuts the motor's push
before the contact receives it. PhysX has an option for this (`solveArticulationContactLast`); the simulator never sets it
(`OmniGibson/omnigibson/physics_backends/physx_backend.py:252`, `apply_engine_settings`; no match for the name in `OmniGibson/omnigibson`).
Correcting it did not change one result on the unused seeds, although it changed all 12 runs (`evidence/state_hashes.txt`: no equal state hash).

# Why the inertia is not the cause
- On an object that is held still the squeeze equals the drive force, whatever the finger's inertia (Newton: nothing accelerates). So no inertia can explain a weak squeeze.
- The dependence is not monotone: on the cookie 0 kg gives 32 N, 0.1 kg 6 N, 1 kg 30 N, 2.25 kg 100 N (`evidence/squeeze.md`; the first 2.4 s of seeds 0-11).
- With the order corrected and no inertia added, the squeeze is near the limit and follows it. Without the correction it does not.

| squeeze, finger 1 / 2 (N), 0.2-0.33 s after closing | cookie, seed 1 | cheese, seed 3 | cheese, seed 9 |
|---|---|---|---|
| as is, limit 100 N | 32 / 32 | 55 / 53 | 33 / 37 |
| **contact last (`demo.diff`), limit 100 N** | 83 / 82 | 93 / 91 | 91 / 98 |
| contact last, limit 50 N (as is at 50 N, Scout: 10, 22, 15-16) | 42 / 42 | 47 / 44 | 47 / 47 |
| contact last, limit 150 N (as is at 150 N, Scout: 51-54, 92, 82-85) | 126 / 125 | 139 / 136 | 138 / 144 |
| as is, speed limit 0.5 instead of 0.25 m/s | 40 / 40 | 74 / 70 | 74 / 77 |
| as is, speed limit 1 m/s | 48 / 50 | 97 / 91 | 92 / 97 |
| inertia 6.25 kg (Scout's correction) | 107 / 107 | 93 / 89 | 92 / 97 |

- The PhysX manual (5.8.0, Articulations, solver order) lists the default order as: contact with movable things, ..., joint drive, position limit, speed limit, contact with
  fixed things. With the option, contact comes after the drive and the speed limit last. It says this gives "potentially stronger normal contact forces" and
  "better gripping behavior", most of all "when the drive is so strong that it continually drives beyond the velocity limit", which is the case here.
  https://nvidia-omniverse.github.io/PhysX/physx/5.8.0/docs/Articulations.html
- IsaacLab pull request 6357 turns the option on for a gripper that closed into its object. https://github.com/isaac-sim/IsaacLab/pull/6357
- Not explained: a model of one finger (`evidence/toy.py`, `toy.txt`) gives the right size as is (19 to 26 N) and 100 N with contact last, but wrongly predicts 96 N at
  0.1 kg (measured 6) and no dependence on the force limit (measured 10, 32, 51 N at 50, 100, 150 N). The order is shown to matter; the exact arithmetic is not.

# Can the inertia value be sourced?
Half of it. The motor side can, for a motor of this class; that the G1 uses it, and its transmission, cannot.
- Motor: 1.68e-3 kg m2 at the output, measured by i2rt on one DM4310-class motor (`motor_params.yml`, commit 8ab8d6f4cb74, https://github.com/i2rt-robotics/i2rt). Damiao's
  table gives 1.80E-05 kg m2 and ratio 10 (https://wiki.seeedstudio.com/damiao_series/), which is 1.8e-3 if that is the rotor side; the measurement supports it.
- The G1 page gives one motor of 57 mm diameter (https://userguide-galaxea.github.io/Product_User_Guide/Guide/A1/Hardware_Guide), the diameter of that motor. No source names it.
- Transmission of the G1: not published. `estimate:` 2.1 to 8.4 kg per finger for 50 to 100 rad per metre of finger travel. i2rt's own gripper (95 mm stroke, same
  motor class) has 138.3 rad/m and 32.14 kg for both fingers, 16.1 kg each (`linear_4310/README.md`).
So a real geared finger does have kilograms of inertia, and the simulator has none. That remains true, but it is not why the squeeze is weak.

# The choice of correction and control
Written before any run of seeds 12-23 with a correction: `evidence/plan.md` (19:38 UTC). It replaced a first plan (`evidence/plan_v1_superseded.md`) that froze the Scout's 6.25 kg;
that flip test was queued and stopped before its first run with the correction. The correction was then chosen for the cause, on seeds 0-11.
- **Correction:** `demo.diff`, the option set to true. There is no value to choose.
- **Control:** finger force limit +5 % and -5 %. Not the inertia +-5 %: the inertia as is is 0, so both of those contain the whole correction. They test how robust
  the correction is, not how easily the scene flips. Round 01 had already run these controls on seeds 12-23 (0 of 24 flip), which was known and favoured the candidate.
- The inertia was not run on seeds 12-23, so its flips there are unknown.

# Flip tests, all of them
| correction | seeds | control | line |
|---|---|---|---|
| **contact last** | 12-23 (unused) | force +-5 % | 0 of 12 results change; a harmless change flips 0 of 24: **does not flip** |
| contact last | 0-23, pooled with 0-11 | force +-5 % | 3 of 24 results change (2 success to failure, 1 failure to success); a harmless change flips 1 of 48: **unclear** (p = 0.105) |
| inertia 6.25 kg, Scout's first, planned analysis | 0-11 | inertia +-5 % | 3 of 12 results change (2 success to failure, 1 failure to success); a harmless change flips 7 of 24: does not flip |
| inertia 6.25 kg, Scout's second analysis, control replaced after the first was seen | 0-11 | force +-5 % | 3 of 12 results change (2 success to failure, 1 failure to success); a harmless change flips 1 of 24: unclear |

All three changes of the correction are bows of the seeds on which it was chosen (0 and 10 lost, 2 saved), and a harmless +5 % of force loses seed 10 too. Seed 2 is the one
that nearly every change saves (Scout). Tables: `evidence/flips_12-23.md`, `evidence/flips_pooled_0-23.md`. The as-is and control runs come from earlier rounds; the correction's are new.

# Second source: 162 recorded bow grasps
Same script, outcome and baseline runs as round 01 (`held` = the grasp assist holds the bow up to 30 actions after closing), from 1 and 2 actions before closing (`evidence/replay_stats.txt`).
| change | held, start 1 / 2 (as is 83 / 87) | outcomes changed of 162, start 1 / 2 | lost, gained |
|---|---|---|---|
| **contact last** | 91 / 94 (p = 0.30 / 0.38) | 46 / 47 | 19, 27 / 20, 27 |
| force +5 % | 82 / 80 | 11 / 17 | 6, 5 / 12, 5 |
| force -5 % | 88 / 87 | 13 / 18 | 4, 9 / 9, 9 |
- The correction changes the outcome of single bow grasps three to four times as often as a harmless change (one-sided p below 1e-4 against each), so the
  defect is not without effect. Losses and gains nearly cancel; the gain in held bows is not significant.
- This does not replace the flip test and does not reopen the case: it is one second of a grasp, not an episode; bows only; the two starts are not independent; and the
  plan gave it no say in the verdict.

# Which explanation holds
The simulated hand squeezes with a third to a half of its force limit because of the solver order. In this scene the grasp assist fixes the item to the hand after 0.3 s of
contact with both fingers, so the squeeze matters only while that contact is being made, and mostly for the light, rigid bow.

# Not done
- The other direction of the objection "a real bow would be crushed and held, not thrown out": no stiffness of a ribbon bow was found (Scout, round 02), so the losses are not claimed to be real.
- Flip test at the maker's 150 N rated force (https://docs.galaxea-dynamics.com/R1Pro/en/docs/2026/): not run, the case was already withdrawn. Seeds 24-35 are the Judge's and were not used.
- Tasks without the grasp assist (`grasping_mode` physical), where the squeeze alone holds the object, are outside this scene. That is where this defect should matter most.
- Upstream: none of the 35 open pull requests sets the option (their diffs were searched on 2026-12-31); GitHub issue search "articulation contact last" found nothing on it.

# Commands (from the workspace root)
```bash
C=pjl/cases/giftbow-R02; H=sim/uplift/e94a72b8f128/probes; export RUN="python3 sim/tools/run.py"
python3 pjl/flip.py --out $C/runs/flips --base $C/base.diff --fix $C/demo.diff --harmless $H/force_up.diff --harmless $H/force_down.diff --seeds 12-23 --all
python3 pjl/flip.py --out $C/runs/flips_pooled --base $C/base.diff --fix $C/demo.diff --harmless $H/force_up.diff --harmless $H/force_down.diff --seeds 0-23 --all
python3 pjl/scout/runs/r02/job.py none $C/evidence/sweep3.py $C/runs/sweep3.jsonl asis,arm01,refl1,refl225,refl4,refl625
python3 pjl/scout/runs/r02/job.py none $C/evidence/sweep4.py $C/runs/sweep4.jsonl clast,v05,v1,clast625,clast50,clast150,clast_nolim
python3 $C/evidence/squeeze_table.py $C/evidence/sweep.jsonl      # evidence/squeeze.md
bash $C/evidence/replays.sh $C/runs/replay/contact_last.jsonl $C/demo.diff      # 13 minutes
R=pjl/cases/giftbow-R01/runs/replay; python3 $C/evidence/replay_stats.py $R/as_is.jsonl $C/runs/replay/contact_last.jsonl $R/force_up.jsonl $R/force_down.jsonl
```
