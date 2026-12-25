80 N m on joint 0 of robot 0, all other joints held, no gravity, this scene (as in torque.py)

| version | air | touch fraction p | highest speed, rad/s | mean speed, 2nd half, rad/s | eq. (7) with this p, rad/s | eq. (7) with drag c w^2, rad/s |
|---|---|---|---|---|---|---|
| as is | as in the model | 0.1086 | 1.763 | 0.895 | 1.006 | 0.859 |
| as is | none | 0.1018 | 2.352 | 1.103 | 1.081 | nan |
| corrected | as in the model | 0.0000 | 2.240 | 2.240 | nan | 2.245 |
| corrected | none | 0.0000 | 12.368 | 9.305 | nan | nan |

I = 6.205 kg m^2, b = 105.3 1/s, c = 15.87 N m s^2/rad^2 (from the last line of the next table), joint damping 0.1 N m s/rad, dry friction 0.1 N m

Corrected, with air: torques on joint 0 that oppose the 80 N m

| time, s | speed, rad/s | air drag, N m | drag/speed^2 | damping, N m | dry friction, N m | acceleration, rad/s^2 |
|---|---|---|---|---|---|---|
| 0.042 | 0.531 | 4.48 | 15.89 | 0.053 | 0.1 | 12.1599 |
| 0.202 | 1.844 | 53.99 | 15.88 | 0.184 | 0.1 | 4.1623 |
| 0.402 | 2.198 | 76.70 | 15.87 | 0.220 | 0.1 | 0.4833 |
| 0.802 | 2.240 | 79.65 | 15.87 | 0.224 | 0.1 | 0.0048 |
| 1.802 | 2.240 | 79.68 | 15.87 | 0.224 | 0.1 | 0.0000 |

Air drag at 2.24 rad/s: 79.7 N m; without robot 0's four finger bodies 34.7 N m; also without its three nearly massless links (mass 1e-8 kg) 0.17 N m

Box that MuJoCo's air drag uses for a body (from its mass and inertia), and the drag torque that disappears without it

| body | mass, kg | inertia, kg m^2 | box sides, m | its share of the drag, N m |
|---|---|---|---|---|
| robot0_right_arm_base_link | 2.07 | 0.0074, 0.00682, 0.00673 | 0.13, 0.15, 0.15 | 0.00 |
| robot0_right_l0 | 5.32 | 0.0652, 0.0511, 0.0186 | 0.07, 0.19, 0.33 | 0.00 |
| robot0_head | 1.58 | 0.0118, 0.00827, 0.00497 | 0.07, 0.18, 0.24 | 0.00 |
| robot0_screen | 0.0001 | 1e-08, 1e-08, 1e-08 | 0.02, 0.02, 0.02 | 0.00 |
| robot0_right_torso_itb | 0.0001 | 1e-08, 1e-08, 1e-08 | 0.02, 0.02, 0.02 | 0.00 |
| robot0_right_l1 | 4.5 | 0.0224, 0.0222, 0.00971 | 0.11, 0.12, 0.22 | 0.00 |
| robot0_right_l2 | 1.75 | 0.0258, 0.0255, 0.00293 | 0.10, 0.11, 0.41 | 0.00 |
| robot0_right_l3 | 2.51 | 0.0102, 0.0097, 0.0037 | 0.09, 0.10, 0.20 | 0.00 |
| robot0_right_l4 | 1.11 | 0.0137, 0.0135, 0.00127 | 0.08, 0.09, 0.37 | 0.01 |
| robot0_right_arm_itb | 0.0001 | 1e-08, 1e-08, 1e-08 | 0.02, 0.02, 0.02 | 0.00 |
| robot0_right_l5 | 1.56 | 0.00474, 0.00423, 0.00191 | 0.07, 0.10, 0.16 | 0.00 |
| robot0_right_l6 | 0.329 | 0.00036, 0.000311, 0.000215 | 0.05, 0.07, 0.09 | 0.00 |
| gripper0_right_gripper_base | 0.3 | 3e-08, 2e-08, 2e-08 | 0.00, 0.00, 0.00 | 0.00 |
| gripper0_right_l_finger | 0.02 | 0.01, 0.01, 0.01 | 1.73, 1.73, 1.73 | 3.92 |
| gripper0_right_l_finger_tip | 0.01 | 0.01, 0.01, 0.01 | 2.45, 2.45, 2.45 | 18.57 |
| gripper0_right_r_finger | 0.02 | 0.01, 0.01, 0.01 | 1.73, 1.73, 1.73 | 3.93 |
| gripper0_right_r_finger_tip | 0.01 | 0.01, 0.01, 0.01 | 2.45, 2.45, 2.45 | 18.62 |
| robot0_right_l4_2 | 1e-08 | 1e-08, 1e-08, 1e-08 | 2.45, 2.45, 2.45 | 12.09 |
| robot0_right_l2_2 | 1e-08 | 1e-08, 1e-08, 1e-08 | 2.45, 2.45, 2.45 | 10.70 |
| robot0_right_l1_2 | 1e-08 | 1e-08, 1e-08, 1e-08 | 2.45, 2.45, 2.45 | 11.75 |

The reach of the lift, as is, robot 0 (state from the log, every joint moving)

| time, s | speed of joint 0, rad/s | air drag, N m | damping, N m | dry friction limit, N m |
|---|---|---|---|---|
| 0.064 | -0.177 | 12.36 | 0.018 | 0.1 |
| 0.960 | -0.244 | 4.37 | 0.024 | 0.1 |

Largest air drag on joint 0 before 2.4 s: 12.36 N m; median 1.91 N m
