# What the equality constraints of robosuite's gripper models tie

| model file | drives | joint(s) moved by each drive | tied by an equality | driven joints tied to each other |
|---|---|---|---|---|
| bd_gripper.xml | 1 | arm_f1x | none | one driven joint |
| fourier_left_hand.xml | 11 | one per joint | none | no |
| fourier_right_hand.xml | 11 | one per joint | none | no |
| inspire_left_hand.xml | 12 | one per joint | none | no |
| inspire_right_hand.xml | 12 | one per joint | none | no |
| jaco_three_finger_gripper.xml | 3 | joint_thumb; joint_index; joint_pinky | joint_thumb with joint_thumb_distal; joint_index with joint_index_distal; joint_pinky with joint_pinky_distal | no |
| null_gripper.xml | 0 |  | none | no driven joint |
| panda_gripper.xml | 2 | finger_joint1; finger_joint2 | none | no |
| rethink_gripper.xml | 2 | r_finger_joint; l_finger_joint | none | no |
| robotiq_gripper_140.xml | 2 | finger_joint; right_outer_knuckle_joint | finger_joint with left_inner_finger_joint; left_inner_finger_joint with left_inner_knuckle_joint; right_outer_knuckle_joint with right_inner_finger_joint; right_inner_finger_joint with right_inner_knuckle_joint | no |
| robotiq_gripper_85.xml | 2 | finger_joint; right_outer_knuckle_joint | none | no |
| robotiq_gripper_s.xml | 4 | finger_1_joint_1; finger_2_joint_1; finger_middle_joint_1; palm_finger_1_joint | finger_middle_joint_1 with finger_middle_joint_2; finger_middle_joint_2 with finger_middle_joint_3; finger_2_joint_1 with finger_2_joint_2; finger_2_joint_2 with finger_2_joint_3; finger_1_joint_1 with finger_1_joint_2; finger_1_joint_2 with finger_1_joint_3; palm_finger_2_joint with palm_finger_1_joint | no |
| suction_gripper.xml | 1 | no joint | none | no driven joint |
| wiping_gripper.xml | 0 |  | none | no driven joint |
| xarm7_gripper.xml | 1 | right_driver_joint + left_driver_joint | right_finger with right_inner_knuckle (loop closure); left_finger with left_inner_knuckle (loop closure); left_driver_joint with right_driver_joint | yes |
