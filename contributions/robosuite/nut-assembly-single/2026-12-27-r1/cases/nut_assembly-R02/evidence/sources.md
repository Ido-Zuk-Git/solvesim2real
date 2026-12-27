# Sources read (Investigator, nut_assembly-R02)

- S1 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/franka_emika_panda/panda.xml
  (saved copy: `pjl/scout/runs/r02/sources/menagerie_panda.xml`) | line 9 default class `panda`
  joint `armature="0.1" damping="1"`; lines 11-13 `finger` class overrides only axis/type/range;
  lines 252-277 actuator `actuator8` is one tendon `split` (both finger joints, coef 0.5) with
  `gainprm="0.01568627451 0 0" biasprm="0 -100 -10"` (position gain 100, velocity feedback 10) and
  `forcerange="-100 100"`, plus an equality constraint between finger_joint1/2. | Menagerie finger
  joint damping 1, armature 0.1, no frictionloss, but with a different actuator model (one tendon
  position/velocity servo kp=100, damping 10) than robosuite's two independent kp=1000 position
  servos with no velocity feedback.
- S2 | https://api.github.com/repos/ARISE-Initiative/robosuite/commits/348ecffec20f35e768eb150204dbd7641d498231
  (and local `git -C sim/robosuite show 348ecffe`) | commit "tune panda and rethink grippers"
  (2021-01-30) changes Panda gripper position actuators `kp` 1000000 -> 1000 and adds
  `armature="1.0" frictionloss="1.0"` to both finger joints while leaving `damping="100"`; applies
  the same block to rethink_gripper.xml. | The finger joint dynamics block is a deliberate tuning
  for robosuite's kp=1000 position servo, not an accidental stale parameter.
- S3 | https://api.github.com/search/issues?q=repo:ARISE-Initiative/robosuite+%22finger_joint%22
  and ...+finger+damping / ...+gripper+damping (read 2026-12-26) | no issue or PR reporting the
  Panda finger damping/armature/frictionloss values as wrong; PR 878 (read by Scout) changes
  arm/hand/finger inertials and arm armatures but leaves these finger joint attributes unchanged.
  | No upstream report confirms this as a bug.
- S4 | https://api.github.com/repos/ARISE-Initiative/robosuite/pulls/864 (body, read 2026-12-26)
  | new SO-101 gripper PR: robosuite scales controller gains by joint-space inertia; with
  hardware-derived servo damping/frictionloss the scripted pick succeeded 23/30 instead of 30/30,
  so the author lowered joint damping/frictionloss to 0.1/0.01. | Upstream robosuite itself treats
  gripper joint damping/frictionloss as task/controller tuning values, not measured hardware data.
