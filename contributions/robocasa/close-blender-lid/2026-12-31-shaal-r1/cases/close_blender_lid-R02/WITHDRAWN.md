minor: 0 of 10 results change (0 success to failure, 0 failure to success); a harmless change flips 0 of 20: does not flip

# What is wrong (real, but it does not decide the result)
- **P1, no seal.** The lid is a rigid shape with play in the jar: plug radius 66.3 mm in an opening of 68.5 mm (Blender020), 62.5 in 64.4 (Blender026), 70.1 in 76.2 (Blender019) (`evidence/push_test.txt`, circles fitted to the compiled shapes). It drops home under its own weight. Real lids are pushed on: "Push the lid onto the container until it locks into place" [S1], "Firmly secure Lid" [S2].
- **P2, friction never chosen.** No colliding blender or lid shape sets `friction` (Scout's grep), so lid on jar has MuJoCo's default 1.0 [S3]. Tables: polystyrene on itself 0.5, polyethylene 0.2, nylon 0.15-0.25, but acrylic 0.8 [S4]. No value was found for plastic on glass or for the lids' actual plastics, so 1.0 is unsupported rather than proved wrong.

# The correction tested (`demo.diff`, written by `evidence/mk.py`)
- P1: 16 points on a ring round the lid's plug, each with a radial spring against the jar wall and dry friction along it, over the last 8 mm before the lid is home. It replaces the Scout's soft layer, which let shapes overlap by 75 to 142 mm.
- P2: friction 0.4 on the blender's and lid's shapes; the fingers' larger value still wins.
- Closing force set to 18 N. Source: a blender lid patent gives a removal force of "up to about 4 pounds" (17.8 N), with 12 to 14 pounds of side force, **with an extra locking ring in place** [S5]. No force for closing a lid was found. That closing takes about as much as removal, and that ordinary lids are of this order, are estimates; hence also half (9 N) and double (36 N).
- Estimates without a source: ring height 8 mm, ring friction 0.3, 1 mm squeeze (more for light lids, whose springs must be softer to stay stable), and P2's 0.4.

Check on lid and jar alone (`evidence/push_test.py`, `.txt`):
- Computed home height agrees with lids that seated as is to 0.7-1.3 mm.
- A level Blender020 lid closes at 15 N push + 4 N weight for the 18 N setting, and 33 + 4 N for 36 N; Blender026 at 25 + 2 N and 49 + 2 N.
- **Limit:** a lid that starts tilted 3 degrees jams and is often not home at 60 N. Blender019 also stops 2 to 3 mm short at 18 N. So the stand-in is, if anything, too hard to close, which favours flips.

# Flip tests
The correction was settled on seeds 0, 3, 19, 20 and frozen before the middle third ran once. The last third was not touched.

| correction | seeds | success to failure | failure to success |
|---|---|---|---|
| **ring 18 N + friction 0.4 (`demo.diff`)** | middle third (unused) | **0 of 10** (harmless: 0 of 20) | 0 |
| ring 9 N + friction 0.4 | middle third | 0 of 10 | 0 |
| ring 36 N + friction 0.4 | middle third | 0 of 10 | 0 |
| ring 18 N only | middle third | 1 of 10 (seed 18) | 0 |
| friction 0.4 only | middle third | 0 of 10 | 0 |
| `demo.diff` | settling seeds 0, 3, 19, 20 | 2 of 4 (0, 19) | 0 |
| ring 18 N only | settling seeds | 0 of 4 | 0 |

- Files: `evidence/flips.md`, `pushes_middle.md`, `pushes_settling.md`; end state of every run in `runs.txt`. The harmless changes move both the ring force and the friction by 5 %. Rows other than the first have no harmless control of their own.
- The verdict is `does not flip`, not `unclear`, so no seeds were added.

# Why it does not decide the result
- The ring does act: in seeds 7, 10, 21 and 26 (Blender020) the lid ends 1.5 mm from its seat as is, and up to 7.7 mm away and 7.0 degrees tilted with the ring alone.
- The benchmark still calls that closed: it allows 40 mm, and 7 degrees in roll and in pitch separately (`robocasa/models/fixtures/blender.py`, `utils/object_utils.py:612`). Seed 21 ends 7.1 degrees off level in total and passes.
- In the logged seed 21 the hand pushes down with at most 11 N (`evidence/press.txt`), less than the lid needs, and leaves it on the seal.
- Seeds 6 and 28 fail as is and with every correction; in seed 28 the lid never reaches the jar.

# Against this withdrawal
- **Near misses.** Seeds 21 and 26 end at 7.1 and 6.2 degrees, close to the limit. Ten pairs cannot exclude a small effect.
- **The Scout's `flips` (5 of 10)** did not come back. Seeds 0 and 14 were already suspect. With the new ring alone 0, 3, 19 and 20 do not change; 14 was not run (its lid of 0.64 g is too light for this ring).
- **Seeds 0 and 19 do flip with friction 0.4.** There the lid (Blender026) ends 21 to 24 mm from its seat as is, still a "success" (seed 0: 18 mm of it sideways, resting on the rim), and the ring never touches the wall. At 0.4 it ends tilted 21 and 15 degrees. Friction alone was `unclear` on the Scout's ten seeds (2 of 10) and changes 0 of 10 here.

# Other explanations tested
- "Known or already fixed": no. Searches of both repositories' issues and pull requests for "gasket" and "seal" gave nothing; "lid" gave robocasa 225, 244 and 256, none about contact by title (2026-12-31).
- "The closing force was chosen too low": refuted for this scene up to 36 N (table above).
- "Artifact of this scene's controller": not pursued, because nothing flips.

# For the next Scout
- A sealing ring would matter for a benchmark that checks that the lid is home. This one accepts a lid lying on its seal.
- What is left of C01 is Blender026's lid resting beside the opening (seeds 0, 19; as is a "success" 21 to 24 mm from the seat). Friction decides those; a sourced value for that plastic is needed first.

# Commands
```bash
C=pjl/cases/close_blender_lid-R02; M=2,6,7,10,18,21,25,26,27,28
python3 sim/tools/run.py --clone $C/runs/sim --base $C/base.diff
python3 $C/evidence/mk.py $C/runs/sim $C/demo.diff 18.0 0.4      # harmless: 17.1 0.38 and 18.9 0.42; ends: 9.0 0.4 and 36.0 0.4
python3 pjl/flip.py --out $C/runs/settle --base $C/base.diff --push ring18=$C/evidence/ring_only.diff --push both18=$C/demo.diff --seeds 0,3,19,20
python3 pjl/flip.py --out $C/runs/flips --base $C/base.diff --fix $C/demo.diff --harmless $C/evidence/harmless_up.diff --harmless $C/evidence/harmless_dn.diff --seeds $M
python3 pjl/flip.py --out $C/runs/push_mid --base $C/base.diff --push both9=$C/evidence/both_9N.diff --push both36=$C/evidence/both_36N.diff --push ring18=$C/evidence/ring_only.diff --push mu04=$C/evidence/friction_only.diff --seeds $M
python3 sim/tools/run.py --seed 21 --out $C/runs/as_is_21 --base $C/base.diff
python3 sim/tools/run.py --seed 21 --out $C/runs/corrected_21 --base $C/base.diff --diff $C/demo.diff
CAP=3G pjl/capped.sh sim/env-5ce6643f3092/bin/python $C/evidence/press.py $C/runs/as_is_21 $C/runs/corrected_21
E=$(python3 -c "import json;print(json.load(open('$C/runs/corrected_21/run.json'))['export'])")
PYTHONPATH=$E CAP=3G pjl/capped.sh sim/env-5ce6643f3092/bin/python $C/evidence/push_test.py $C/runs/as_is_21 9 18 36   # any logged run of the blender wanted
```

# Sources
- S1 | https://www.manualslib.com/manual/1278207/Kemar-Ksb-200.html?page=50 | "Two-Part Lid", quoted above.
- S2 | https://producthelp.kitchenaid.com/Countertop_Appliances/Blenders_and_Hand_Blender/K150_Series_Blender/Operation/How_to_Use_the_KitchenAid_Blender | step 3: "Firmly secure Lid and Lid Center Cap in the Jar."
- S3 | https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html | geom `friction`, default "1 0.005 0.0001".
- S4 | https://www.engineeringtoolbox.com/friction-coefficients-d_778.html | table, clean and dry; no row for polycarbonate, ABS, polypropylene or plastic on glass.
- S5 | https://patents.google.com/patent/US9439538B2/en | detailed description, the paragraph beginning "After the locking ring 40 is collapsed and inserted": side force "between about 12 and about 14 pounds", removal force "up to about 4 pounds of pressure". No closing force given.

Minutes spent: about 27 (budget 60).
