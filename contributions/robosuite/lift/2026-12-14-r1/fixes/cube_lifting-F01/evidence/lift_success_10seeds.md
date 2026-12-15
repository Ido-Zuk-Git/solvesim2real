Seeds 0-2 from pjl/fixes/cube_lifting-F01/runs/gen9, seeds 3-9 from pjl/fixes/cube_lifting-F01/runs/lift9 (spread.py --diag). Final fix (GRASP_IMPRATIO 3e3, export pinned-df2f85d3da480b18). Hold rotation: rotation of the object relative to
the grip site over the 5 s hold, over the seeds lifted on both sides.

| config | lifted as is | lifted fixed | seeds lifted on one side only | hold rot ° as is: median / max | fixed: median / max |
|---|---|---|---|---|---|
| Lift_PandaGripper | 10/10 | 10/10 | none | 8.04 / 23.68 | 0.07 / 0.09 |
| Lift_RethinkGripper | 7/10 | 7/10 | none | 4.47 / 5.55 | 0.05 / 0.07 |
| Lift_Robotiq85Gripper | 4/10 | 5/10 | s3 F | 10.03 / 24.24 | 1.92 / 12.91 |
| Lift_robotSawyer | 10/10 | 10/10 | none | 5.64 / 28.45 | 0.11 / 0.23 |
| Lift_robotKinova3 | 3/10 | 5/10 | s3 F, s9 F | 13.19 / 29.83 | 0.65 / 3.36 |
| Stack | 10/10 | 10/10 | none | 6.80 / 24.12 | 0.09 / 0.13 |
| PickPlaceCan | 10/10 | 10/10 | none | 0.33 / 1.09 | 0.07 / 0.16 |

Equality-coupled grippers (seeds 3-9: runs/coupled9, lift_success.sh COUPLED=1):

| config | lifted as is | lifted fixed | seeds lifted on one side only | hold rot ° as is: median / max | fixed: median / max |
|---|---|---|---|---|---|
| Lift_Robotiq140Gripper | 10/10 | 10/10 | none | 8.29 / 14.83 | 0.16 / 1.85 |
| Lift_RobotiqThreeFingerGripper | 7/10 | 5/10 | s2 A, s8 A | 4.30 / 4.87 | 2.27 / 13.40 |
| Lift_RobotiqThreeFingerDexterousGripper | 9/10 | 9/10 | none | 6.22 / 8.92 | 2.45 / 7.97 |
| Lift_XArm7Gripper | 9/10 | 9/10 | none | 0.50 / 4.94 | 0.50 / 4.94 |
