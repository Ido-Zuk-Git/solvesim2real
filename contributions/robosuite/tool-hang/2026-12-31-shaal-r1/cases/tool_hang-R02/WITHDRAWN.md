minor: 5 of 30 results change (3 success to failure, 2 failure to success); a harmless change flips 12 of 120: unclear

Real but without a shown effect on results: the loose wrench has an invented damping of 0.0005 Nms/rad. The pooled test says `flips`, but the flips do not follow the damping, so I could not refute "chance" and withdraw the case. `E/` below is `evidence/`.

## What is wrong
- `robosuite/models/objects/composite_body/ratcheting_wrench.py:149` gives the wrench's free joint `damping="0.0005"`. The only reason in the code is the comment "be consistent with round-nut.xml". Stand and frame have none.
- MuJoCo's own documentation calls this undesirable: "physical free bodies do not have nonzero stiffness, damping, friction or armature" (S1). So it is neither intended nor documented behaviour of the engine.
- Free spin from 5 rad/s across the handle, no gravity, no contact, no controller (`E/decay.csv`, `E/spin_as_is.csv`, `E/spin_corrected.csv`): as is, down to 1/e in 0.53 s and 0.12 rad/s left after 2 s. With damping 0 and MuJoCo's air model still on, 4.78 rad/s left.
- The damping torque at 5 rad/s is 0.0025 Nm. estimate: 0.000038 Nm for real air, 65 times less, from a flat-plate drag coefficient of 1.28 (S2) on the wrench's outline with both rings taken as solid (`E/page_numbers.txt`).
- The same value is on seven objects in `robosuite/models/objects/xml_objects.py` (:16, :31, :57, :72, :87, :102, :130). They are not in this scene and were not tested.

## Flip tests
Correction: damping 0 (`demo.diff`), frozen before the middle third was run. Four harmless changes: damping +-5 % and, as the Scout asked, wrench density +-5 %.

| test | correction | harmless | verdict | file |
|---|---|---|---|---|
| unused middle third, damping 0 | 5 of 30 | 12 of 120 | unclear | `E/flips.md` |
| pooled with the first third, damping 0 | 12 of 60 | 23 of 240 | flips (p = 0.026) | `E/flips_pooled.md` |
| the same 60 pairs, damping 0.00002 | 1 of 60 | 23 of 240 | does not flip | `E/flips_pooled_air.md` |

## Which explanation holds: this scene flips at small disturbances
- Damping 0.00002 removes 96 % of the damping, so physically it is almost the same correction. If removing the damping caused the flips, it would flip about as many results. It flips 1 of 60, and none of the 30 unused pairs. All 60 of its runs differ from the as-is runs in state hash, so the change did act.
- The two versions disagree with each other on 13 of 60 results. Together they flip 13 of 120, against 23 of 240 for harmless changes, p = 0.42; on the unused middle third 5 of 60 against 12 of 120 (`E/two_versions.txt`).
- 10 of the 12 seeds that damping 0 flips also flip under a harmless change (`E/split_pooled.txt`). Against the density control alone, 12 of 60 is not clearly more than 14 of 120, p = 0.10.
- The half of the pooled pairs that favours the correction is the first third, on which the candidate was chosen (7 of 30 there).
- Seed 3 of `demo`, one of the two seeds that only damping 0 flips: the two wrench paths are already 10 mm apart at 31.5 s, while the hand holds the wrench; it is let go at 35.95 s (`E/diverge.txt`). In the as-is run the damping torque then peaks at 0.0027 Nm, 1.6 % of gravity's torque about the ring with the handle level, 0.163 Nm (`E/torques.txt`, `E/page_numbers.txt`).

## Why this is not sent on as a case
`investigator.md` lets a case go on when only the pooled result is `flips`. It also requires a withdrawal when an alternative cannot be refuted, and the 0.00002 test supports the alternative "chance" directly. That test was queued together with the pooled test, before either result was known. One bias to know: 0.00002 had been one of two versions compared on 10 first-third pairs, where it flipped none and damping 0 flipped 3 (`E/settle.md`).

## Not done
- The flip test with open pull request 888 (friction of the same wrench) as the base was started and stopped unfinished; it gives no result.
- No other controller was tried, and no measurement of a real wrench's spin was found.
- No `case.md` and no `explanation.html` were written. `E/key.mp4` and `E/angles/` show seed 3, as is and with damping 0.
- An effect in scenes where a loose object swings or rolls freely, such as the nut and can objects above, is not excluded.

## Sources
- S1 | https://raw.githubusercontent.com/google-deepmind/mujoco/main/doc/XMLreference.rst | section body/freejoint | free bodies have no damping
- S2 | https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/shape-effects-on-drag/ | "Values of the Drag Coefficient" | flat plate Cd = 1.28

## Commands
```bash
CASE=pjl/cases/tool_hang-R02; RUN="python3 sim/tools/run.py"; PY=$(python3 sim/tools/run.py --python)
export PJL_TMP=$PWD/$CASE/runs/exports   # with the default cache sim/.exports a new diff does not apply
bash $CASE/evidence/fliptest.sh $CASE $CASE/runs/flips
bash $CASE/evidence/pooled.sh $CASE $CASE/demo.diff $CASE/runs/flips_pooled
bash $CASE/evidence/pooled.sh $CASE $CASE/evidence/damp_air.diff $CASE/runs/flips_pooled_air
python3 $CASE/evidence/split.py $CASE/runs/flips_pooled/flips.json
python3 $CASE/evidence/two_versions.py $CASE/runs/flips_pooled/flips.json $CASE/runs/flips_pooled_air/flips.json $CASE/runs/flips/flips.json
$RUN --seed 3 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 3 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
MUJOCO_GL=disabled PYTHONPATH=$PJL_TMP/robosuite-5ce6643f3092-pinned-nodiff $PY $CASE/evidence/decay.py $CASE/evidence/decay.csv
bash $CASE/evidence/spin.sh $CASE $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence
$PY $CASE/evidence/page_numbers.py $CASE/evidence/spin_as_is.csv $CASE/evidence/spin_corrected.csv $CASE/runs/as_is
$PY $CASE/evidence/torques.py $CASE/runs/as_is
$PY $CASE/evidence/diverge.py $CASE/runs/as_is $CASE/runs/corrected
```
