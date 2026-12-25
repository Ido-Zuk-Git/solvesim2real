not a bug: a real Rethink hand set up to grip this 20 mm bar opens no wider than the simulated one (55.8 mm against 60.1 mm); with the real stroke, "0 of 10 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 20: does not flip"

## Candidate
C01: "Sawyer's gripper opens only about half as far as the real one" (`robosuite/models/assets/grippers/rethink_gripper.xml:14-15`).

## Explanation that holds: the real system would do the same
The candidate compared the joint coordinate (11.5 mm against 20.8 mm) and left out where the fingers are mounted and where they close.
- Real hand: each finger travels 0 to 20.833 mm, so the gap changes by 41.7 mm [S1, S2]. The fingers bolt into slots 1-4, at
  (slot - 1) x 9.5 - 11 mm from the centre [S1]. The slot chooses which 41.7 mm window of gaps the hand covers.
- Simulated hand: the finger body is fixed at 10 mm and its joint goes down to -11.5 mm. The closed finger is then at -1.5 mm, which is
  exactly the real slot 2. Rethink's own example end effector uses this finger (`standard_narrow`) in slot 2 on both sides [S3].

| hand (gap between the pads, `evidence/slots.txt`) | closed, mm | open, mm | stroke of the gap, mm |
|---|---|---|---|
| real, slots 2+2 (same 1+3), pads as in robosuite | 14.1 | 55.8 | 41.7 |
| real, next wider (2+3 or 1+4): cannot close on the 20 mm bar | 23.6 | 65.3 | 41.7 |
| simulated, as is, commanded range | 14.1 | 60.1 | 46.0 |
| simulated, Scout's correction (`evidence/diffs/full.diff`) | 14.1 | 78.8 | 64.7 |

As is, the simulated hand already opens slightly wider than the real one. The Scout's correction gives a hand that closes as in slot 2 and opens
as in a much wider slot: a stroke 1.55 times the real one. Whatever the slot or tip, a hand with this stroke that closes on a 20 mm bar opens to at
most 20 + 41.7 = 61.7 mm (joint 12.28 mm in the simulated frame).
Measured in the logs of sawyer seed 0 (`evidence/gap.txt`): pad gap about 60 mm while told to open as is (t = 2-7.75 s), 78.8 mm with the correction.

## Flip tests
`sawyer`, seeds 0-9 (the Scout's seeds; 10-19 were not run); harmless = opening end +-5 % (`up.diff`, `down.diff`). Closing end unchanged throughout.

| opening, joint mm (gap mm) | diff in `evidence/diffs/` | line printed by flip.py |
|---|---|---|
| 20.833 (78.8), Scout's | `full` | 5 of 10 results change (0 success to failure, 5 failure to success); a harmless change flips 0 of 20: flips |
| 19 (75.1) | `s19` | 5 of 10 results change (0 / 5); 0 of 20: flips |
| 17 (71.1) | `s17` | 5 of 10 results change (0 / 5); 0 of 20: flips |
| 15 (67.1) | `s15` | 4 of 10 results change (0 / 4); 0 of 20: flips |
| 13.5 (64.1) | `s13p5` | 2 of 10 results change (0 / 2); 0 of 20: unclear |
| 12.3 (61.7), upper bound for any real setup | `s12p3` | 2 of 10 results change (0 / 2); 0 of 20: unclear |
| 9.333 (55.8), slot 2, command only | `slot2` | 1 of 10 results change (1 / 0); 0 of 20: unclear |
| 9.333 (55.8), slot 2, command, joint stop and start position | `slot2_full` | 0 of 10 results change (0 / 0); 0 of 20: does not flip |

(a / b) = success to failure / failure to success. Full tables: `evidence/flips*.md` (`flips.md` = `full`).
The Scout's five rescues repeat, but the significant ones need openings of 67 mm or more, which no real setup able to hold this bar has.
The two rescues at the 61.7 mm bound are not significant, and no slot pair gives that gap with these pads.

## Other explanations
- A swapped pair of ranges (typing error): the two `ctrlrange` values do mirror the joint ranges. Their effect is still a closing target past the
  joint stop, which supplies the grip force, and an opening of 60.1 mm, close to the real one. The Scout found that a plain swap loses 4 of 10
  results (`pjl/scout/runs/r01/flip_open_swap/flips.md`). Intent is not documented; the values date from the 2018 release (`db4a44ff`).
- Known upstream: one web search for an issue on this file found none.

## What is left, and what was not settled
- Real but minor: the joint stop (20.833 mm) and the start position (`rethink_gripper.py`, `init_qpos`) allow a 78.8 mm gap that a slot-2 hand cannot
  reach, so the hand partly shuts at the start of an episode. Correcting this flips nothing (`slot2_full`).
- The failures of `sawyer` therefore need another cause: the hands are 22-24 mm off centre (Scout's measurement). C02 was not examined here.
- The slot-2 gaps use robosuite's box pads. With the 8 mm radius half-round tip of Rethink's description, gaps are 7.6 mm smaller; slots 2+3 then
  could close on the bar and would open to 57.7 mm (computed by hand from [S1, S4]), still less than the 60.1 mm as is.
- Rethink's printed manual was not read (manualslib refused, 403; the SDK wiki no longer resolves). A search summary of a Berkeley usage guide gives a
  44 mm throw (page not opened). With 44 mm the bound is 64 mm, the `s13p5` row: 2 of 10, unclear.

## Sources
- S1 | https://raw.githubusercontent.com/RethinkRobotics/intera_common/master/intera_tools_description/urdf/electric_gripper/rethink_electric_gripper.xacro | `l_finger_offset`, `r_finger_offset`, both finger joint limits | 9.5 mm pitch, -11 mm, 0..20.833 mm
- S2 | https://raw.githubusercontent.com/RethinkRobotics/intera_sdk/master/intera_interface/src/intera_interface/gripper.py | `MAX_POSITION`, `MIN_POSITION`, defaults of `open()` and `close()` | 41.667 mm, 0
- S3 | https://raw.githubusercontent.com/RethinkRobotics/intera_common/master/intera_tools_description/urdf/electric_gripper/example_end_effector.urdf.xacro | finger, slot and tip arguments | `standard_narrow`, slot 2 both sides (tip `basic_hard_tip`)
- S4 | https://raw.githubusercontent.com/RethinkRobotics/intera_common/master/intera_tools_description/urdf/electric_gripper/fingers/half_round_tip.xacro | collision cylinder | radius 8 mm, 4.5 mm inward

## Commands
```bash
C=pjl/cases/two_arm_lift-R01
python3 $C/evidence/slots.py
# per row, NAME = full, s19, s17, s15, s13p5, s12p3, slot2, slot2_full (run with PJL_SLOTS=4 PJL_CAP_SIM=2G)
python3 pjl/flip.py --out $C/runs/flips_NAME --fix $C/evidence/diffs/NAME.diff --harmless $C/evidence/diffs/up.diff --harmless $C/evidence/diffs/down.diff --seeds 0-9 --base $C/base.diff --scene "sawyer=python3 sim/tools/run.py --variant sawyer"
python3 sim/tools/run.py --variant sawyer --seed 0 --base $C/base.diff --out $C/runs/as_is                                       # then with
python3 sim/tools/run.py --variant sawyer --seed 0 --base $C/base.diff --diff $C/evidence/diffs/full.diff --out $C/runs/corrected
sim/env-5ce6643f3092/bin/python $C/evidence/gap.py $C/runs/as_is $C/runs/corrected
```
