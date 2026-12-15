# What starts the slide in Robotiq85 seed 5 (return point 2)

Config: Lift, Panda + Robotiq85Gripper, seed 5, grasp offset 0 (and -0.1 mm), depth -0.01 m (generality2.sh / lift_perturbed.sh).
As is = export pinned-nodiff; fixed = final export pinned-6e285116fb5e8dd7. For Lift it gives the same trajectories as the export reviewed before (the clear_objects part is not used in Lift; Lift grasp hash 0ae6f9ec on both, runs/ret/t2 and t4).

Commands (workspace root; E = export; PY = $(python3 pjl/run.py --python)):
```bash
PYTHONPATH=$E SIM_ROOT_ROBOSUITE=$E MUJOCO_GL=disabled pjl/capped.sh $PY pjl/fixes/cube_lifting-F01/scripts/slide_onset.py --gripper Robotiq85Gripper --seed 5 --offset 0.0 --depth -0.01 [--sub 11.64 11.71] --out pjl/fixes/cube_lifting-F01/evidence/slide_onset/r85_s5_{A,F}.json
PYTHONPATH=$E ... $PY pjl/fixes/cube_lifting-F01/scripts/snap_replay.py --gripper Robotiq85Gripper --seed 5 --offset 0.0 --depth -0.01 --t 11.670 --settings impratio=3000 impratio=3000,tolerance=1e-12 impratio=3000,tolerance=1e-15,iterations=1000 impratio=3000,nowarm impratio=20 impratio=10000 impratio=300 --out .../r85_s5_replay_11670.json
PYTHONPATH=$E ... snap_replay.py ... --t 11.668 | 11.670 --settings impratio=3000 impratio=20 --out .../r85_s5_replay_11.668.json | r85_s5_replay_11.670.json   (all contacts and constraint forces)
PYTHONPATH=$E(as is) ... snap_replay.py ... --t 11.670 --settings impratio=20 --out .../r85_s5_A_replay_11.670.json
PYTHONPATH=$E ... slide_onset.py ... --offset -0.0001 --out .../r85m_s5_{A,F}.json; snap_replay.py ... --offset -0.0001 --t 8.5 --out .../r85m_s5_{A,F}_replay_8.5.json
```

## Sequence, fixed, offset 0 (r85_s5_F.json, every env.step; substeps 11.64-11.71 s)
| t (s) | cube rotation since hold start (°) | loaded cube contacts: f_n (N), friction use | slip at contacts (mm/s) | Newton iterations | passive linkage |
|---|---|---|---|---|---|
| 8.05-11.65 | 0.01 -> 0.956 (0.026 °/s) | 4: fingertips 9.75 / 9.79, pads 2.57 / 2.53; use 0.14-0.52 | 0.003-0.004 | 1 | coupling tendons 1.883 / 1.863 -> 1.945 / 1.926 (limit range +-1); inner-finger joints -0.484 / -0.479 -> -0.501 / -0.496 rad |
| 11.670 -> 11.672 (one 2 ms substep) | 0.9596 -> 0.9600 | same 4 contacts, same points, same penetration (0.815 / 0.92 / 0.817 / 0.911 mm); forces 0.54 / 0 / 0.54 / 0 N | 0.004 (no slip yet) | 9 | inner-finger joint velocities 0 -> -6.21 / +1.15 rad/s |
| 11.674-11.71 | 0.999 -> 1.73 | forces back to 4-12 N, pads at use 1.0 | 20-62 | 5-14 | linkage oscillates (tendons 1.90-2.03) |
| 11.75-13.0 | 2.06 -> 12.91 | repeated: forces collapse and return, pads at use 1.0 | | | |

## What the collapse at 11.672 s is
- **Not the impratio switching**: the held condition is true at every step of the hold (`held` field), impratio is 3e3 throughout.
- **Not a solver artefact**: replaying that substep from the saved state (snap_replay.py, r85_s5_replay_11670.json) gives the same forces and joint velocities with tolerance 1e-12, with tolerance 1e-15 and 1000 iterations, and with warmstart disabled (identical to 4 digits).
- **Not caused by the impratio value**: the same replay with impratio 20 (the model's value) for that substep collapses the same way: cube forces 0.35 / 0 / 0.83 / 0 N, inner-finger velocity -5.98 / +1.06 rad/s (impratio 300: 0.53 / 0.56 N; 1e4: 0.54 / 0.54 N).
- **The trigger is the gripper's own linkage.** All contacts and constraint forces at 11.668 and 11.670 s (r85_s5_replay_11.668.json, _11.670.json):
  - the Robotiq85's passive links are in deep self-collision during the whole hold: left/right inner finger vs inner knuckle penetrate 9.07 / 9.10 mm and carry about 141 N each; outer finger vs inner knuckle 4.0 / 4.05 mm, about 64 N;
  - at 11.670 s two new contact points appear between the left inner finger and the left inner knuckle (4 contacts instead of 2, same depth -9.07 mm). The self-contact forces redistribute (141 -> 107 + 111 N); the coupling tendon's limit force goes 0.070 -> 0.327; the left inner finger is kicked open at -6.2 rad/s; and the fingertips unload from the cube.
  - The only coupling between the passive joints is a fixed tendon per finger (robotiq_gripper_85.xml: stiffness 0.4, range -1..1, limited). Its length is 1.85-2.05 throughout (both offsets, fixed; 1.97-2.04 as is), so its limit is permanently violated and acts as a soft constraint. The joints have no damping, armature or frictionloss (finger_joint, inner_finger, inner_knuckle: 0). So the linkage drifts slowly under the grasp load in both versions: as is, tendons 1.984 / 1.997 -> 2.042 / 2.023 over the hold.
- **Why only with the fix in this seed**: the grasp forms differently while the fingers close. The held condition is true from the first two-sided touch (step 90), while the fingers are still closing. At the start of the hold the passive inner fingers are at -0.484 / -0.479 rad, against -0.377 / -0.383 as is, so the linkage is folded 9 mm into itself. A reading consistent with this (not traced substep by substep through the closing): with stiffer friction the fingertips stick on the cube, and the driven knuckle keeps closing by folding the passive inner fingers. As is, the linkage stays near its free shape: inner finger vs knuckle 0.63 mm and 7.6 N, no outer-finger contact, 12 loaded cube contacts (r85_s5_A_replay_11.670.json). As is, the cube instead creeps throughout, to 6.05° at the end of the hold.
- **Same mechanism at offset -0.1 mm** (3.75° -> 19.58°): the same 9.08 mm / 142 N linkage self-penetration at 8.5 s (r85m_s5_F_replay_8.5.json; as is 0.64 mm / 7.7 N), creep inside the cone (use <= 0.47, slip 0.003-0.004 mm/s) until 10.50 s, then at 10.55 s the cube forces drop from 9.6 / 2.5 N to 0.54 N in one step with 9 Newton iterations, followed by repeated linkage snaps and sliding at the friction limit (r85m_s5_F.json).

## Conclusion
The slide is a real loss of grasp at the friction limit. What starts it is the robosuite Robotiq85 model: a passive linkage coupled only by an overstretched soft tendon, with links interpenetrating by 9 mm, which changes its self-contact set and kicks the fingers off the cube. A real 2F-85 has a rigid closed four-bar linkage that neither drifts nor interpenetrates. So this onset is not real behaviour. It is also not produced by the impratio change: the same substep with impratio 20 collapses the same way. The fix reaches it only by forming a different (stuck instead of creeping) grasp while closing. Follow-up, outside this fix: model the 2F-85 linkage as a closed chain (equality constraints, as robosuite's Robotiq140 does), or stop its links from colliding with each other.
