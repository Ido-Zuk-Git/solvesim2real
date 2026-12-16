# Ruling pickplace-R01

## reran
From the workspace, bash pjl/cases/pickplace-R01/runs/judge/repro.sh repeated both seed 552 runs, both video commands, check.py and sample.py for each run. Measurements matched after path normalization. Videos and sampler outputs matched byte for byte. Commands and comparisons are in runs/judge/notes.md.

## explanation_check
correct
returned to the Investigator: yes

## sources_check
- S1 | confirmed
- S2 | confirmed
- S3 | confirmed

## alternatives_tried
- Resampling alone explains the difference | runs/judge/fixed.py applies the guard to the original origins. The cereal change alone raises the threshold from 65 to 77.3 mm across the observed 66.131 mm separation. | refuted
- The XML edits alter collision geometry or inertia | runs/judge/fixed.py compares compiled meshes, masses and inertias across runs. They agree. | refuted
- Contact approximation, floor contact or later motion creates the apparent intersection | runs/judge/evidence/results.txt shows a shared interior ball before integration using independent hull planes. | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | A ball of radius 4.1647 mm lies inside both rigid packages at reset, violating nonpenetration. |
| Q2 | yes | All six corrected grocery pairs have disjoint hulls, satisfying that necessary physical constraint. |
| Q3 | yes | Only the four radius sites changed. Holding the original origins fixed shows that the cereal change alone rejects this overlap. |
| Q4 | yes | A disk smaller than the maximum vertex radius cannot guarantee clearance when yaw is chosen after sampling. |
| Q5 | yes | Real rigid packages cannot start in this shared volume. The mismatch exists before any controller action. |
| Q6 | no | PickPlace enables the simulator’s explicit overlap check. The undersized radii come from its bundled assets. |
| Q7 | yes | Reset geometry, the signed vertical test, fixed-origin comparison and successful sampling exclude the plausible alternatives for this claim. |

## overall
bug

## deciding_reason
At 66.131 mm the original horizontal test admits a demonstrably intersecting pair even though the vertical rejection condition holds. Bounding the horizontal footprints excludes that same placement.

## open_doubts
The other three radii also underbound their assets but are unnecessary to reject this particular pair. Broader sampling bias and effects on bounding-box consumers remain for a general fix. Changed poses prevent attributing all later motion to the overlap.
