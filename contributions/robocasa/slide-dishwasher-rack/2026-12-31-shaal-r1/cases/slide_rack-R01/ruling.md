# Ruling slide_rack-R01

## reran
First launch: `python3 pjl/reproduce.py pjl/cases/slide_rack-R01 --out pjl/cases/slide_rack-R01/runs/judge/reproduce`: the logged runs of seed 7, limit.json, no_stop.json, geometry.json, demos.json and the videos were made again and match; its flip tests came from the cache. Own fresh tests: `pjl/flip.py --fresh` on 20 pairs of the last third (runs/judge/flips), the same with pull request 878 (runs/judge/flips878), and the variants guard and guard_abort on 10 seeds (runs/judge/guard).
After the return: the key numbers of seed 7 (as is, corrected, guard) recomputed from the logs with runs/judge/check2.py; all match case.md and the page. The Investigator's new 8-seed guard test was not re-run: its command, raw table and arithmetic were read, and it agrees with my own 10 seeds.

## explanation_check
correct
returned to the Investigator: yes

## sources_check
- S1 | confirmed: joint 2 at 1.7628 rad (FER); "immediate motion abort"; the position condition is written for commanded angles, as the case says
- S2 | confirmed
- S3 | confirmed as now worded: the authors' statement; none of their trials reached the limit
- S4 | confirmed: throws on measured angles; also calls automatic error recovery, now said
- S5 | confirmed: 0.1 rad margin
- S6 | confirmed: arms guided by hand, position among several limits
- S7 | confirmed
- S8 | confirmed: users disagree on how to recover
- S9 | confirmed
- S10 | confirmed: osc_impedance.cpp lines 224-242
- S11 | confirmed: "All controllers include virtual joint walls"

## alternatives_tried
- real controllers guard the limit themselves, so a real arm never passes it | the deoxys rule alone and with the abort, 10 seeds of the last third (runs/judge/guard/pushes.md): 0 and 8 of 10 results change; deoxys' weak avoidance force between 0.1 and 0.25 rad was not modelled | refuted for the deoxys rule; a stiffer wall does avoid the limit (evidence/variants.md, wall: 8 of 8 succeed), but the simulator's controller has none
- the flip comes from an error the correction adds, not from the abort | seed 6 logged (runs/judge/seed6.txt): the runs first differ at 5.452 s, one step after joint 2 passes its limit; the arm then moves at most 0.0053 rad | refuted
- the open pull request 878 (arm inertias) removes the effect | flip test with it applied (runs/judge/flips878) | refuted: 8 of 20 results still change

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | Seed 7: joint 2 is past its 1.7628 rad limit for 5.37 s while the arm moves the rack the last 206 mm; the real arm has an error for exactly this |
| Q2 | yes | Corrected, the arm stops at the crossing and the rack stays 204 mm out, as the maker's limit and error flag imply |
| Q3 | yes | The runs are identical until the crossing; the correction acts only after it, and it alone changes the result |
| Q4 | yes | Torques applied with no look at the joint limits predict an arm that works on at its limit |
| Q5 | yes | 72 of 75 recorded demonstrations pass the limit and nothing reports it; the page now states the limits of the sources and of the claim |
| Q6 | no | No document says it is intended; the only task that checks joint limits ends the episode there |
| Q7 | yes | Soft stop, tolerance, wider FR3 range, scene controller and the deoxys guard are all tested and refuted; a stiffer guard would be a different controller from the simulated one |
| Q8 | yes | Own fresh test on unused seeds: 17 of 20 results change, against 1 of 40 for harmless changes |

## flips
17 of 20 results change (17 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
with https://github.com/ARISE-Initiative/robosuite/pull/878 applied: 8 of 20 results change (8 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips

## overall
bug

## deciding_reason
The simulator applies the arm's torques without looking at the joint limits, so the Panda finishes the task while leaning on a limit at which the real arm reports an error and aborts; adding only that abort turns 17 of 20 unused runs from success to failure.

## open_doubts
- No source shows a torque-driven Franka arm being stopped at this limit in a test, and none gives a tolerance; the case rests on the maker's limit and error flag, a driver program and the statement in S3.
- A real arm run with a stiff joint wall (panda-py has such walls) may stay inside the limit and finish the task; a fix could offer such a guard, a reported abort, or both.
- Whether an arm that recovers after the abort could still finish was not tested.
- The last wording changes of the page were made after the final reader run and were read by the Judge only.
