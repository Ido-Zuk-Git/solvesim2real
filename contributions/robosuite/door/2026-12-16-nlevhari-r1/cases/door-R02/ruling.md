# Ruling door-R02

## reran
From the workspace root, with C=pjl/cases/door-R02, J=$C/runs/judge, R=$J/second and PY from SCENE.md (not included), the first review ran `bash "$J/repro.sh" > "$J/repro.log" 2>&1` and `bash "$J/runcheck.sh"`. These covered both seed 0 runs, the three angles, the handle clip, its poster, the measurements and independent checks on the logs. The as-is state hash matched the pinned baseline. Both runs succeeded. The maximum latch difference was 0.062278 rad at 8.710 s.

After the return I used the same Judge replays and ran `MUJOCO_GL=disabled python3 -B sim/tools/execution.py "$PY" "$C/evidence/measure.py" "$J/as_is" "$J/corrected" --out "$R/report.json" --trace "$R/trace.csv"` and `MUJOCO_GL=disabled python3 -B sim/tools/execution.py "$PY" "$R/recheck.py" > "$R/recheck.txt"`. The updated report and trace, all four videos and the poster match the case byte for byte. Commands, measurements and figure checks are in `runs/judge/notes.md`.

## explanation_check
correct
returned to the Investigator: yes

## sources_check
- S1 | confirmed
- S2 | confirmed
- S3 | confirmed
- S4 | confirmed
- S5 | confirmed
- S6 | confirmed
- S7 | confirmed
- S8 | confirmed
- S9 | confirmed
- S10 | confirmed
- S11 | confirmed
- S12 | confirmed
- S13 | confirmed

## alternatives_tried
- A different principal frame could put both tensors inside the stated shapes. | `runs/judge/second/recheck.py` bounds every orientation. The smallest latch moment is 0.0111013 kg·m² against a spindle ceiling of 0.0023176. The smallest central RMS along any panel normal is 30.40 mm against 20 mm. | refuted
- A scalar reflected inertia could account for the latch discrepancy. | `runs/judge/check.py` reconstructs the off-diagonal joint entry at 8.726 s. Its magnitude is 0.011124 kg·m² against at most 0.001903 for the rigid latch. A diagonal addition cannot supply the difference. Both armatures are zero. | refuted
- The apparent load comes from misassigning a pad or stop torque. | `runs/judge/check.txt` and `runs/judge/second/report.json` give −1.775648 N·m from the pad, zero from the stop, and −2.806073 N·m for spindle inertia. Including hinge acceleration closes the spindle balance within 10⁻⁸ N·m. | refuted
- A frame or sign error in projecting fluid forces creates the positive hinge torque. | `runs/judge/second/recheck.py` independently projects the logged motion at 6.022 s. The latch couple and force moment give +35823.23 and +3.40 μN·m at the hinge. Total air power is negative in `runs/judge/check.txt`. | refuted
- The two corrected distributions could each fit alone yet occupy the same space. | `runs/judge/second/recheck.txt` verifies the revised five blocks by independent integration. The two panel blocks preserve the tensor and clear the spindle by 7.701 mm. Rotation preserves the lever and tip clearances along the spindle. | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The latch exceeds its inertia ceiling by a factor of 7.603, and the panel requires 30.52 mm RMS distance from a midplane with faces only 20 mm away. |
| Q2 | yes | Five disjoint internal blocks reproduce both demo tensors at the original masses and centers, giving spindle inertia 0.00025169 kg·m² and panel RMS 10.50 mm. |
| Q3 | yes | Only the two central tensors change. Each isolated swap changes hinge inertia at reset and its body's air torque at identical motion. |
| Q4 | yes | The explicit moments, masses and dimensions in the locked door asset violate rigid-body bounds before any action or simulation step. |
| Q5 | yes | At the logged acceleration the spindle inertia term reaches 2.806 N·m in magnitude against a physical ceiling of 0.3691 N·m. The same tensors distort the air loads during manipulation. |
| Q6 | no | MuJoCo implements its documented model. Robosuite retained the moments of a different assembly [S3] with no specified auxiliary load or calibration [S4–S6, S12–S13]. |
| Q7 | yes | The support bounds, independent balance, fixed-state tests, asset history and joint clearance checks rule out the plausible alternatives for the stated bodies. |

## overall
bug

## deciding_reason
No nonnegative mass distribution inside either modeled body can supply its assigned tensor [S1,S2]. The isolated replacements remove both violations and change measured joint loads with the scene and engine settings fixed.

## open_doubts
The benchmark identifies no measured internal layout or drag curve. The demonstration establishes feasible inertias. Its −4,222 rad/s² latch acceleration at 8.620 s and the exact contact trajectory remain unvalidated.
