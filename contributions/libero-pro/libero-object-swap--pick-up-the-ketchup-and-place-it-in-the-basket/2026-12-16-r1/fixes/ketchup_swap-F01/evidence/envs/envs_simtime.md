| config | fix active | sim_s median without / with [s] | Δ % | wall_s paired diff median [%] |
|---|---|---|---|---|
| Lift:Panda:default:0 | yes | 1.853 / 1.809 | -2.4 | +3.3 |
| Stack:Panda:default:0 | yes | 1.808 / 1.826 | +1.0 | +1.7 |
| PickPlaceCan:Panda:default:0 | yes | 2.074 / 2.138 | +3.1 | +2.9 |
| NutAssemblySquare:Panda:default:0 | yes | 2.175 / 2.174 | -0.0 | +1.0 |
| Door:Panda:default:0 | yes | 1.705 / 1.751 | +2.7 | -0.5 |
| Wipe:Panda:default:0 | yes | 2.032 / 2.083 | +2.5 | -0.5 |
| ToolHang:Panda:default:0 | yes | 2.254 / 2.158 | -4.2 | -3.3 |
| TwoArmLift:Panda+Panda:default:0 | yes | 3.628 / 3.791 | +4.5 | +2.0 |
| TwoArmPegInHole:Panda+Panda:default:0 | yes | 2.813 / 2.837 | +0.8 | +1.3 |
| Lift:Panda:OSC_POSITION:0 | yes | 1.815 / 1.715 | -5.5 | -0.6 |
| Lift:Panda:JOINT_POSITION:0 | yes | 1.194 / 1.105 | -7.4 | -0.2 |
| Lift:Panda:JOINT_TORQUE:0 | yes | 1.100 / 1.074 | -2.4 | +2.4 |
| Lift:Panda:IK_POSE:0 | yes | 1.558 / 1.553 | -0.3 | -2.9 |
| Lift:PandaOmron:default:0 | yes | 2.498 / 2.425 | -2.9 | -1.0 |
| Lift:PandaDexRH:default:0 | yes | 1.931 / 1.947 | +0.8 | +0.7 |
| Lift:Sawyer@PandaGripper:default:0 | yes | 1.770 / 1.831 | +3.4 | -0.6 |
| Lift:Sawyer:default:0 | no | 1.895 / 1.848 | -2.5 | +0.1 |
| Lift:IIWA:default:0 | no | 2.152 / 2.108 | -2.0 | -2.0 |
| Lift:UR5e:default:0 | no | 2.119 / 2.166 | +2.2 | +0.1 |
| Lift:Kinova3:default:0 | no | 1.955 / 1.919 | -1.9 | -1.5 |
| Lift:Jaco:default:0 | no | 1.710 / 1.809 | +5.8 | +0.1 |
| Lift:XArm7:default:0 | no | 1.814 / 1.758 | -3.1 | -2.5 |
| Door:Sawyer:default:0 | no | 1.880 / 1.949 | +3.7 | +4.2 |
| TwoArmLift:Baxter:default:0 | no | 3.204 / 3.306 | +3.2 | -2.6 |

fix active=yes: n=80 pairs; wall_s paired diff median +0.07 % (IQR -2.5 .. +3.3); sim_s paired diff median +0.04 % (IQR -3.8 .. +3.6)

fix active=no: n=40 pairs; wall_s paired diff median -1.44 % (IQR -2.6 .. +2.1); sim_s paired diff median -1.75 % (IQR -4.5 .. +1.7)
