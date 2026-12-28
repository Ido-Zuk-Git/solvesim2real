minor: 2 of 40 results change (2 success to failure, 0 failure to success); a harmless change flips 0 of 80: unclear

Case hammer_handover-R01, candidate C01 (P1 weight, P2 friction, P3 grip force). Withdrawn: the three values are wrong, but when all
three are corrected the grip never decides a result differently. `C` = `pjl/cases/hammer_handover-R01`, `R` = `pjl/scout/runs/r01`.

## what is wrong (stays on record)
- P1: the steel-textured head has 200-500 kg/m^3 (`robosuite/models/objects/composite/hammer.py:55,57`; the docstring, line 26, says ratio 4, the code uses 2).
  Seed 9 weighs 0.190 kg; with handle 700 kg/m^3 and a steel head 2.455 kg (`evidence/contact.txt`).
- P2: handle friction 3-5, finger pads 2 (`hammer.py:56`; `robosuite/models/assets/grippers/panda_gripper.xml:35,45`), against about 0.7-0.95 for rubber on dry wood [S3].
- P3: each finger is capped at 20 N (`panda_gripper.xml:10-11`). The real hand takes the force as a command: Franka's own grasp example uses 60 N [S1]; rating 70 N continuous [S2].

## flip test
`demo.diff` changes all three: density 700 with head ratio 11.2, friction 0.7 (torsional 0.005), 70 N with kp 5000. Harmless: the same parameters 5 % up and down.
| correction | seeds | result |
|---|---|---|
| all three, 70 N | 0-9, 50-59, both variants (`evidence/flips.md`) | 2 of 40, harmless 0 of 80: unclear |
| all three, 70 N | 10-19 `opposed` (`evidence/flips_opposed10.md`) | 0 of 10, harmless 0 of 20: does not flip |
| all three, 60 N | 0-9, both variants (`evidence/force60.txt`; corrected side only) | 2 of 20 fail, seed 9 in both variants |
| all three, 70 N (Scout) | 0-9, 40-49, both variants | 2 of 40 |
| ordinary 0.36-0.94 kg hammer, 20 N, friction as is (Scout) | 0-9, both variants | 0 of 20 |

Seeds 20-39 `opposed` and 10-19 `parallel` were not looked at.

**The two flips are not the claimed physics.** Both are seed 9, and in both arm 0 never lifts the hammer (`evidence/fails.txt`). In the logged `opposed` run
the hammer falls off the table at t = 0.38 s, in phase `above`, before any finger touches it: with a steel head its centre of mass starts
19.7 mm beyond the edge of the 0.3 m wide table (as is: 20.7 mm inside; `evidence/topple.txt`). The random placement was made for a light head and no longer
fits. Without seed 9, no result changes at 70 N: 0 of 48 new pairs in this case's two tests.

## explanations tested
- **"The flips of the weight (5 of 20) or of weight + friction (13 of 20) make the case": not defensible.** They need the 20 N cap, which is itself a part
  of the candidate and too low. Two of the 5 and two of the 13 are again seed 9 toppling. Seed 1 shows the rest: with weight + friction at 20 N it is lost in
  `hold` (pads 20 N); with 70 N as well it succeeds (`evidence/contact.txt`). The Scout's 40 N variant still flips 6 of 20 (2 of them seed 9), so the outcome
  depends on the commanded force; choosing a low one to obtain flips would be choosing the result.
- **"The real system would do the same": holds for the result.** At 60-70 N and friction 0.7 the corrected simulation hands the hammer over whenever it stays on the
  table, as the uncorrected one does. This is simulation; no real handover was measured.
- **"Intended simplification": not settled.** Neither the docs nor the commit titles of `hammer.py` give a reason for the values. `docs/algorithms/sim2real.md:18` says
  in general that friction and contact parameters do not fully capture reality. Two web searches found no upstream issue; the tracker itself was not searched.
- **"An artifact of the controller": not the cause.** It reads neither mass nor friction (`SCENE.md (not included)`), and the only failures come before it grasps.

## best argument against withdrawing
The motion does change. In seed 1, corrected, the hammer swings to 89.5 degrees in arm 1's fingers and slides 14 mm along the handle, and the success test, which ignores the angle,
still passes. A task or test that needs the hammer's orientation could flip; this one does not.

## leads for the Scout (not worked)
- The success test accepts a hammer hanging straight down from the receiving hand.
- The placement range lets the head overhang the table; it matters only once the head has a realistic mass.

## sources
- S1 | https://raw.githubusercontent.com/frankarobotics/libfranka/main/examples/grasp_object.cpp | line 46, `gripper.grasp(grasping_width, 0.1, 60)`; the third argument is "Grasping force in N" (`include/franka/gripper.h`, line 88) | read (copies in `runs/web/`)
- S2 | https://datasheets.globalspec.com/ds/franka-emika/hand/2e833b4e-2350-41e8-ac1c-60e095452aac | 70 N continuous, 140 N maximum | search summary only; the page is refused by the proxy
- S3 | https://web.mae.ufl.edu/designlab/Class%20Projects/Background%20Information/Friction%20coefficients.htm | rubber on dry wood 0.7 (hard), 0.95 (soft) | search summary only; the page is refused by the proxy
- estimate: steel 7840 kg/m^3 (textbook value); wooden handle 700 kg/m^3 (typical hardwood). The friction of Franka's own fingertips on wood was not found; 0.7 is the low end of S3.

## commands
```bash
C=pjl/cases/hammer_handover-R01; R=pjl/scout/runs/r01; PY=sim/env-5ce6643f3092/bin/python
bash $C/runs/flips.sh                       # both flip tests
python3 sim/tools/run.py --seed 9 --out $C/runs/log_as_is_s9 --base $C/base.diff
python3 sim/tools/run.py --seed 9 --out $C/runs/log_demo_s9 --base $C/base.diff --diff $C/demo.diff      # and seed 1: log_demo_s1
python3 sim/tools/run.py --seed 1 --out $C/runs/log_massfric_s1 --base $C/base.diff --diff $R/diffs/massfric.diff
pjl/capped.sh $PY $C/runs/contact.py $C/runs/log_as_is_s9 $C/runs/log_demo_s9 $C/runs/log_massfric_s1 $C/runs/log_demo_s1
pjl/capped.sh $PY $C/runs/topple.py $C/runs/log_as_is_s9 $C/runs/log_demo_s9 $C/runs/log_demo_s1
python3 $C/runs/fails.py $C/runs/flips $C/runs/flips_opposed10 $R/flip/{mass,massforce,massfric,massfricforce40,clawfric,massfricforce}
# 60 N: run.py --seed 0..9 --variant opposed|parallel --diff $C/runs/demo60.diff --no-log --out $C/runs/force60/<variant>_<seed>
```
