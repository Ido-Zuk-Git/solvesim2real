MuJoCo skips contacts between a body and its parent, except when the parent is fixed to the world.  So for every robot class
(environment Lift, default gripper; Sawyer also on other bases, in Stack) this lists the pairs of a robot link / the fixed part it is
jointed to, with N random joint positions: how often the pair is in the contact list, and the smallest gap, read from the
contact list with the detection margin raised to 2 mm.  'joint pair' = the two bodies are parent and child in the model file;
'other fixed' = the link against another fixed part (pedestal, torso, legs).
| robot | base | shape 1 | shape 2 | kind | excluded in the model | touching | smallest gap, mm |
|---|---|---|---|---|---|---|---|
| Panda | default | link0_collision | link1_collision | joint pair | no | 0/200 | 0.997 |
| Sawyer | default | base_col | link0_collision | joint pair | no | 200/200 | -1.67e-13 |
| Sawyer | default | base_col | head_collision | joint pair | no | 0/200 | above 2 |
| Sawyer | default | base_col | screen_collision | joint pair | no | 0/200 | above 2 |
| UR5e | default | base_col | shoulder_col | joint pair | no | 0/200 | 3.58e-06 |
| PandaDexRH | default | link0_collision | link1_collision | joint pair | no | 0/200 | 0.997 |
| PandaDexLH | default | link0_collision | link1_collision | joint pair | no | 0/200 | 0.997 |
| XArm7 | default | g0_vis | g1_vis | joint pair | no | 0/200 | 0.2 |
| Sawyer | RethinkMinimalMount | base_col | link0_collision | joint pair | no | 0/200 | 5.55e-14 |
| Sawyer | RethinkMinimalMount | base_col | head_collision | joint pair | no | 0/200 | above 2 |
| Sawyer | RethinkMinimalMount | base_col | screen_collision | joint pair | no | 0/200 | above 2 |
| Sawyer | NullMount | base_col | link0_collision | joint pair | no | 197/200 | 0 |
| Sawyer | NullMount | base_col | head_collision | joint pair | no | 0/200 | above 2 |
| Sawyer | NullMount | base_col | screen_collision | joint pair | no | 0/200 | above 2 |

'Other fixed' pairs that never touch are not listed: 92 pairs.

- Baxter on default: robot self-contacts at the start pose: none
- IIWA on default: robot self-contacts at the start pose: gripper0_right_left_inner_finger_collision / gripper0_right_left_inner_knuckle_collision (-8.51 mm); gripper0_right_left_outer_finger_collision / gripper0_right_left_inner_knuckle_collision (-0.433 mm); gripper0_right_left_outer_knuckle_collision / gripper0_right_left_inner_knuckle_collision (-3.89 mm); gripper0_right_right_inner_finger_collision / gripper0_right_right_inner_knuckle_collision (-8.51 mm); gripper0_right_right_outer_finger_collision / gripper0_right_right_inner_knuckle_collision (-0.433 mm); gripper0_right_right_outer_knuckle_collision / gripper0_right_right_inner_knuckle_collision (-3.89 mm)
- Jaco on default: robot self-contacts at the start pose: none
- Kinova3 on default: robot self-contacts at the start pose: gripper0_right_left_inner_finger_collision / gripper0_right_left_inner_knuckle_collision (-4.84 mm); gripper0_right_left_outer_finger_collision / gripper0_right_left_inner_knuckle_collision (-0.57 mm); gripper0_right_right_inner_finger_collision / gripper0_right_right_inner_knuckle_collision (-4.84 mm); gripper0_right_right_outer_finger_collision / gripper0_right_right_inner_knuckle_collision (-0.57 mm)
- Panda on default: robot self-contacts at the start pose: none
- Sawyer on default: robot self-contacts at the start pose: link0_collision / base_col (-1.67e-13 mm)
- UR5e on default: robot self-contacts at the start pose: gripper0_right_left_inner_finger_collision / gripper0_right_left_inner_knuckle_collision (-4.84 mm); gripper0_right_left_outer_finger_collision / gripper0_right_left_inner_knuckle_collision (-0.57 mm); gripper0_right_right_inner_finger_collision / gripper0_right_right_inner_knuckle_collision (-4.84 mm); gripper0_right_right_outer_finger_collision / gripper0_right_right_inner_knuckle_collision (-0.57 mm)
- SpotWithArm on default: robot self-contacts at the start pose: none
- SpotWithArmFloating on default: robot self-contacts at the start pose: none
- PandaOmron on default: robot self-contacts at the start pose: none
- Tiago on default: robot self-contacts at the start pose: gripper0_left_left_inner_finger_collision / gripper0_left_left_inner_knuckle_collision (-4.84 mm); gripper0_left_left_outer_finger_collision / gripper0_left_left_inner_knuckle_collision (-0.57 mm); gripper0_left_right_inner_finger_collision / gripper0_left_right_inner_knuckle_collision (-4.84 mm); gripper0_left_right_outer_finger_collision / gripper0_left_right_inner_knuckle_collision (-0.57 mm); gripper0_right_left_inner_finger_collision / gripper0_right_left_inner_knuckle_collision (-4.84 mm); gripper0_right_left_outer_finger_collision / gripper0_right_left_inner_knuckle_collision (-0.57 mm); gripper0_right_right_inner_finger_collision / gripper0_right_right_inner_knuckle_collision (-4.84 mm); gripper0_right_right_outer_finger_collision / gripper0_right_right_inner_knuckle_collision (-0.57 mm)
- GR1 on default: robot self-contacts at the start pose: none
- GR1FixedLowerBody on default: not built: AssertionError: WHOLE_BODY_MINK_IK controller is specified, but not imported or loaded
- GR1ArmsOnly on default: robot self-contacts at the start pose: none
- GR1FloatingBody on default: robot self-contacts at the start pose: none
- PandaDexRH on default: robot self-contacts at the start pose: none
- PandaDexLH on default: robot self-contacts at the start pose: none
- XArm7 on default: robot self-contacts at the start pose: none
- Sawyer on RethinkMinimalMount: robot self-contacts at the start pose: none
- Sawyer on NullMount: robot self-contacts at the start pose: link0_collision / base_col (0 mm)
- Sawyer on OmronMobileBase: robot self-contacts at the start pose: none
