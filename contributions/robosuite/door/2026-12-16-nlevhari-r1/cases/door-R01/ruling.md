# Ruling door-R01

## reran
From the workspace root, with `C=pjl/cases/door-R01`, `J=$C/runs/judge` and the scene commands from SCENE.md (not included), the first review ran `source "$J/reproduce.sh"` and `source "$J/probes.sh"`. All 13 logged replays matched the Investigator's state hashes, log digests and scene metrics. The recalculated metrics, poster, key clip and three camera clips matched byte for byte.

After the return I verified that the demo patch, measurement code and metrics were unchanged. I ran `bash "$J/return_control.sh"` for the added three no-log controls, `MUJOCO_GL=disabled python3 -B sim/tools/execution.py "$PY" "$J/audit.py"`, `python3 -B "$J/return_check.py"` and `python3 -B "$J/render_return.py"`. Results agree with the revised case. Commands, measurements and figure checks are in `runs/judge/notes.md` and the corresponding scripts and outputs.

I read the full demo diff against the pinned source. The physical range block starts at robot.xml line 6, with joint 5 on line 10. The other edits change the identified body mass distributions and the Panda effort path at reset and at fixed_base_robot.py lines 152–153. Geometry, total moving mass, armature, gains, air, scene, actions and tools are unchanged.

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
- S14 | confirmed
- S15 | confirmed

## alternatives_tried
- Controller inertia alone explains the load | In runs/judge/probes.sh, disabling air alone moved the 1 s replay torque from −26.342 to −10.548 N·m. At identical state and drive the passive torque difference was +15.052 N·m (return_audit.txt). | refuted
- The apparent load comes from choosing axes for an isotropic tensor | The compiled axes give +14.72837 N·m from paired quadratic spin. Rotating the basis affects the approximation but cannot change the 2.449 m equivalent side or the impossible trace. See runs/judge/audit.py and return_check.txt. | refuted
- The compensated link effort could pass the external command test | Removing gravity, joint losses and the full joint 5 armature contribution still gives −2495 N·m/s across the two milliseconds (runs/judge/return_audit.txt, S1, S3, S4). | refuted
- Widening joints 1–4 caused the change | Restoring their original ranges alone reproduced all three full demo hashes in runs/judge/return_control.log. The joint 5 cap alone reduces the seed 0 hinge to 0.000000590 rad (E1, cap). | refuted
- Contact, logging or altered inputs produced the peak | The first contact follows every excess sample on all three seeds. Logged commands equal motor forces, forward evaluation reproduces forces, and all logged action streams match the fixed inputs (E1 and runs/judge/return_audit.txt). | refuted

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | Each pad's inertia trace exceeds its mass and size bound by a factor of 10,417. The gravity-free command also jumps 14.201 N·m where two updates allow less than 2 N·m (E1, S1, S4). |
| Q2 | yes | The fitted bodies satisfy the bounds, joint 5 peaks at the specified 12 N·m and the gravity-free step rate falls to 999 N·m/s on all three seeds (E1, S1, S2, S5). |
| Q3 | yes | Changing only the tip tensors at fixed motion reduces air torque from +15.052 to +0.325 N·m. Separate cap, rate and successive body tests isolate the remaining effects (E1, E3, E5). |
| Q4 | yes | The pad entries alone imply a metre-scale fluid box, and the physical actuator block allows ±80 N·m at a joint specified for ±12 N·m (E2, S2, S10). |
| Q5 | yes | The spurious load precedes touch, the command cannot transfer unchanged in external torque mode, and identical actions lose the opening on all three seeds (E1, S1–S4). |
| Q6 | no | MuJoCo implements its documented fluid law. The incompatible inertias and effort range belong to robosuite's Panda model and have no documented physical justification (E2, S9–S13). |
| Q7 | yes | Fixed-state substitution, force reconstruction, compensation checks and isolated replays exclude the competing causes of the measured precontact load and excess effort. |

## overall
bug

## deciding_reason
At 1 s the two pads alone contribute +14.727 N·m of the +15.052 N·m air load while joint 5 delivers −26.342 N·m. Both the impossible pad inertia and the incorrect joint 5 range independently affect the replay.

## open_doubts
The uniform mesh fit estimates mass distribution. S6 gives reference estimates and S7 explains why identification need not be unique. The demo limits total motor torque and the change in gravity-free command. Peak gravity-free joint 5 commands still reach 12.204 and 12.268 N·m on seeds 1 and 2, above the S1 recommendation (E1). The 2 ms endpoint test cannot certify startup, individual 1 ms updates, filtering or friction compensation. Real door performance remains unmeasured.
