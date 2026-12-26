67 models compiled; geoms that can touch something and have a torsional coefficient above 0.01 m

| model | friction (sliding, torsional m, rolling m) | condim | geoms | sliding x bounding radius (m) | above it |
|---|---|---|---|---|---|
| object BottleObject | 0.95 0.3 0.1 | 3 | 1: obj_g1 | 0.098 to 0.098 | 1 of 1 |
| object BreadObject | 0.95 0.3 0.1 | 4 | 1: obj_g0 | 0.038 to 0.038 | 1 of 1 |
| object CanObject | 0.95 0.3 0.1 | 4 | 1: obj_g0 | 0.051 to 0.051 | 1 of 1 |
| object CerealObject | 0.95 0.3 0.1 | 4 | 1: obj_g0 | 0.087 to 0.087 | 1 of 1 |
| object DoorObject {'lock': False} | 1 1 1 | 3 | 1: obj_panel | 0.365 to 0.365 | 1 of 1 |
| object DoorObject {'lock': True} | 1 1 1 | 3 | 1: obj_panel | 0.365 to 0.365 | 1 of 1 |
| object LemonObject | 0.95 0.3 0.1 | 4 | 1: obj_g0 | 0.042 to 0.042 | 1 of 1 |
| object MilkObject | 0.95 0.3 0.1 | 4 | 1: obj_g0 | 0.080 to 0.080 | 1 of 1 |
| object RoundNutObject | 0.95 0.3 0.1 | 4 | 9: obj_g0, obj_g1, obj_g2, obj_g3 ... | 0.026 to 0.030 | 9 of 9 |
| object SquareNutObject | 0.95 0.3 0.2 | 4 | 1: obj_g0 | 0.044 to 0.044 | 1 of 1 |
| object SquareNutObject | 0.95 0.3 0.1 | 4 | 4: obj_g1, obj_g2, obj_g3, obj_g4 | 0.030 to 0.044 | 4 of 4 |
| gripper JacoThreeFingerDexterousGripper | 1 0.5 0.01 | 3 | 6: gripper0_thumb_proximal_collision, gripper0_thumb_distal_collision, gripper0_index_proximal_collision, gripper0_index_distal_collision ... | 0.034 to 0.035 | 6 of 6 |
| gripper JacoThreeFingerDexterousGripper | 2 0.05 0.001 | 3 | 3: gripper0_thumb_tip_collision, gripper0_index_tip_collision, gripper0_pinky_tip_collision | 0.046 to 0.046 | 3 of 3 |
| gripper JacoThreeFingerGripper | 1 0.5 0.01 | 3 | 6: gripper0_thumb_proximal_collision, gripper0_thumb_distal_collision, gripper0_index_proximal_collision, gripper0_index_distal_collision ... | 0.034 to 0.035 | 6 of 6 |
| gripper JacoThreeFingerGripper | 2 0.05 0.001 | 3 | 3: gripper0_thumb_tip_collision, gripper0_index_tip_collision, gripper0_pinky_tip_collision | 0.046 to 0.046 | 3 of 3 |
| gripper PandaGripper | 2 0.05 0.0001 | 3 | 2: gripper0_finger1_pad_collision, gripper0_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment Door / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment Door / Panda | 1 1 1 | 3 | 1: Door_panel | 0.365 to 0.365 | 1 of 1 |
| environment Lift / Panda | 2 0.05 0.0001 | 3 | 4: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision, gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 4 of 4 |
| environment NutAssembly / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment NutAssembly / Panda | 0.95 0.3 0.2 | 4 | 1: SquareNut_g0 | 0.044 to 0.044 | 1 of 1 |
| environment NutAssembly / Panda | 0.95 0.3 0.1 | 4 | 13: SquareNut_g1, SquareNut_g2, SquareNut_g3, SquareNut_g4 ... | 0.026 to 0.044 | 13 of 13 |
| environment NutAssemblyRound / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment NutAssemblyRound / Panda | 0.95 0.3 0.2 | 4 | 1: SquareNut_g0 | 0.044 to 0.044 | 1 of 1 |
| environment NutAssemblyRound / Panda | 0.95 0.3 0.1 | 4 | 13: SquareNut_g1, SquareNut_g2, SquareNut_g3, SquareNut_g4 ... | 0.026 to 0.044 | 13 of 13 |
| environment NutAssemblySingle / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment NutAssemblySingle / Panda | 0.95 0.3 0.2 | 4 | 1: SquareNut_g0 | 0.044 to 0.044 | 1 of 1 |
| environment NutAssemblySingle / Panda | 0.95 0.3 0.1 | 4 | 13: SquareNut_g1, SquareNut_g2, SquareNut_g3, SquareNut_g4 ... | 0.026 to 0.044 | 13 of 13 |
| environment NutAssemblySquare / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment NutAssemblySquare / Panda | 0.95 0.3 0.2 | 4 | 1: SquareNut_g0 | 0.044 to 0.044 | 1 of 1 |
| environment NutAssemblySquare / Panda | 0.95 0.3 0.1 | 4 | 13: SquareNut_g1, SquareNut_g2, SquareNut_g3, SquareNut_g4 ... | 0.026 to 0.044 | 13 of 13 |
| environment PickPlace / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlace / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment PickPlaceBread / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlaceBread / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment PickPlaceCan / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlaceCan / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment PickPlaceCereal / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlaceCereal / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment PickPlaceMilk / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlaceMilk / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment PickPlaceSingle / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment PickPlaceSingle / Panda | 0.95 0.3 0.1 | 4 | 4: Milk_g0, Bread_g0, Cereal_g0, Can_g0 | 0.038 to 0.087 | 4 of 4 |
| environment Stack / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment ToolHang / Panda | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment ToolHang / Panda | 0.95 0.3 0.1 | 4 | 16: tool_hole1_hc_0, tool_hole1_hc_1, tool_hole1_hc_2, tool_hole1_hc_3 ... | 0.007 to 0.008 | 16 of 16 |
| environment ToolHang / Panda | 0.95 0.3 0.1 | 3 | 1: tool_handle_g0 | 0.079 to 0.079 | 1 of 1 |
| environment TwoArmHandover / ['Panda', 'Panda'] | 2 0.05 0.0001 | 3 | 4: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision, gripper1_right_finger1_pad_collision, gripper1_right_finger2_pad_collision | 0.024 to 0.024 | 4 of 4 |
| environment TwoArmLift / ['Panda', 'Panda'] | 2 0.05 0.0001 | 3 | 4: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision, gripper1_right_finger1_pad_collision, gripper1_right_finger2_pad_collision | 0.024 to 0.024 | 4 of 4 |
| environment TwoArmTransport / ['Panda', 'Panda'] | 2 0.05 0.0001 | 3 | 4: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision, gripper1_right_finger1_pad_collision, gripper1_right_finger2_pad_collision | 0.024 to 0.024 | 4 of 4 |
| environment Lift / Jaco | 1 0.5 0.01 | 3 | 6: gripper0_right_thumb_proximal_collision, gripper0_right_thumb_distal_collision, gripper0_right_index_proximal_collision, gripper0_right_index_distal_collision ... | 0.034 to 0.035 | 6 of 6 |
| environment Lift / Jaco | 2 0.05 0.001 | 3 | 3: gripper0_right_thumb_tip_collision, gripper0_right_index_tip_collision, gripper0_right_pinky_tip_collision | 0.046 to 0.046 | 3 of 3 |
| environment Lift / PandaOmron | 2 0.05 0.0001 | 3 | 2: gripper0_right_finger1_pad_collision, gripper0_right_finger2_pad_collision | 0.024 to 0.024 | 2 of 2 |
| environment Lift / SpotWithArm | 0.8 0.02 0.01 | 6 | 4: leg0_FR, leg0_FL, leg0_RR, leg0_RL | 0.029 to 0.029 | 0 of 4 |
| environment Lift / SpotWithArmFloating | 0.8 0.02 0.01 | 6 | 4: leg0_FR, leg0_FL, leg0_RR, leg0_RL | 0.029 to 0.029 | 0 of 4 |
