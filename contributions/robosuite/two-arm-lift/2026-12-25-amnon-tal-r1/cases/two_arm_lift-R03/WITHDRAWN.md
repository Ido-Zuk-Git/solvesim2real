not shown to be a bug: the "real" friction and damping are Gazebo tuning values, not measurements of a Sawyer; no source gives the real values, and the flips need about the full Gazebo values and a controller without integral action

## Candidate
C01: "Sawyer's arm joints move almost without friction" (`robosuite/models/robots/robot_model.py:76-77`: 0.1 N m and 0.1 N m s/rad on every joint; joint 5 has damping 0.2).
P1 (friction) and P2 (damping) take their reference from the same lines of one file, so both fall together.

## Explanation that holds: the reference describes a simulator setting, not the robot
That the real friction is close to robosuite's 0.1 N m is **not** shown either. What is missing is a real value to correct to.
- The values sit inside `<xacro:if value="$(arg gazebo)">` [S1]. Rethink changed them by hand along with its Gazebo controller gains [S2]:

| commit | message | j0 friction / damping | j3 friction / damping |
|---|---|---|---|
| 2fe61d9 (2017-05-01) | "Adds initial URDF damping and frict vals for sim" | 5 / 5 | 5 / 5 |
| 32339cb (2017-05-24) | "Lowered friction and damping on j4-j6 ... Based on a conversation with the Controls team" | 5 / 5 | 5 / 5 |
| b343de0 (2018-03-13) | "URDF tweaks in order to make Gazebo happy: ... re-tuned joint damping and friction for simulation" | 5 / 15 | 5 / 15 |
| 61784a5 (2018-03-16) | "Made the <dynamics> tag values lower in accordance with tuned gains" | 2 / 5 | 0.5 / 1 |
| 5d95c53 (2018-04-16) | "Additional damping for j0 joint" | 5 / 10 | 0.5 / 1 |

  Joint 3 went from 5 to 0.5 N m in three days, and joint 0 from 2 back to 5 a month later. No commit cites a measurement.
- The other MuJoCo model of this robot (MuJoCo Menagerie) uses 0.3 N m on j0-j3, 0.1 on j4-j6 and damping 0.1 [S3], close to robosuite. It gives no
  measurement either.
- The real joints are series elastic, with a Harmonic Drive and force sensing at each joint [S4]. In such an actuator the output force is the spring
  deflection times its stiffness, so "the force errors usually caused by friction and torque ripple are reduced" [S5]. The motor and gear friction is
  therefore not what a torque-commanding controller such as OSC_POSE sees. How much is left on a Sawyer was not found.
- Baxter, the sister robot, has friction 0 and damping 0.7 in Rethink's file [S6]: another simulation setting, and quite different.

## Flip tests
`sawyer`, seeds 0-9 (10-19 left for the Judge), `--base base.diff`; harmless = today's values +-5 %. (a / b) = success to failure / failure to success.

| friction and damping | diff in `evidence/diffs/` | line printed by flip.py | seeds that flip |
|---|---|---|---|
| Gazebo values (Scout's correction) | `full` | 3 of 10 results change (3 / 0); 0 of 20: flips | 0, 2, 9 |
| 0.75 x | `x0.75` | 2 of 10 results change (2 / 0); 0 of 20: unclear | `evidence/flips_x0.75.md` |
| 0.5 x (Scout's run, `r03/flip_half`) | - | 1 of 10 results change (1 / 0); 0 of 20: unclear | Scout's table |
| 0.25 x | `x0.25` | 1 of 10 results change (0 / 1); 0 of 20: unclear | `evidence/flips_x0.25.md` |
| Menagerie | `menagerie` | 0 of 10 results change (0 / 0); 0 of 20: does not flip | none |

The Scout's result repeats, but of the levels tested only the full Gazebo values give the verdict `flips`. The uncertain number decides the verdict.

## Does only this scene's controller get there? Largely yes
Same scene, but the script adds a slow integral of its own pose action (1 per s, capped), the usual remedy for a standing error
(`evidence/integral.py`, results `evidence/integral.txt`):

| script | as is | with Gazebo values | flips |
|---|---|---|---|
| as in the scene (control: state hashes equal the flip-test runs, 20 of 20) | 9/10 | 6/10 | 3 (seeds 0, 2, 9) |
| with the integral | 10/10 | 9/10 | 1 (seed 1) |

So the three lost results come from friction together with a script that never corrects the standing error (8-9 mm above the handle, Scout's
`r03/mech_logx_fix.txt`) and goes on after 6 s. One integral gain was tried; 1 of 10 does not prove that friction has no effect.

## Evidence for the candidate, not refuted
- On a real Sawyer, one paper reports an error of 10 mm with Rethink's own impedance controller, 1 mm with its position control and 0.1 mm with the
  authors' own controller [S7]. A standing error of this size is thus plausible in reality. The paper does not give the cause (friction, gravity
  model, payload or stiffness), so no friction value follows from it.
- Commit 32339cb followed "a conversation with the Controls team", so someone who knew the robot influenced the wrist values.
- One generic value for joints rated from 9 to 80 N m is certainly not a measurement.

## Other explanations
- Intended: the code comment says "By default, set small frictionloss and armature values" (`robot_model.py:75`): a generic default, not a claim about Sawyer.
- Chance: refuted at the full values (harmless changes flip 0 of 20).

## Not settled
- The friction left at a Sawyer joint under torque control. Twelve web searches (names of the robot with friction, identification, inverse dynamics, torque
  loop) found no measurement. Rethink's SDK pages (sdk. and support.rethinkrobotics.com) no longer resolve, and its "Advanced Specs" PDF timed out.
- What would reopen it: recorded torques and positions of a real Sawyer moving slowly in both directions (half the torque difference is the friction).
  At about the Gazebo values the case would stand for this script; at half or less these seeds show no verdict.
- No case files (video, `case.md`, `explanation.html`) were made.

## Sources
- S1 | https://raw.githubusercontent.com/RethinkRobotics/sawyer_robot/master/sawyer_description/urdf/sawyer_base.urdf.xacro | `<dynamics>` of right_j0 to right_j6 | friction 5, 2, 2, 0.5, 1, 0.5, 0.5; damping 10, 5, 5, 1, 2, 1, 1; only with `gazebo` true
- S2 | https://github.com/RethinkRobotics/sawyer_robot/commits/master/sawyer_description/urdf/sawyer_base.urdf.xacro | messages (GitHub API) and diffs of the five commits | table above; the text of b343de0 is also in https://github.com/RethinkRobotics/sawyer_simulator/pull/35
- S3 | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/rethink_robotics_sawyer/sawyer.xml | joint defaults, lines 22-31 | 0.3, 0.3, 0.1 N m (large, medium, small joints), damping 0.1; README and CHANGELOG name no measurement
- S4 | https://spectrum.ieee.org/sawyer-rethink-robotics-new-robot | text and list of specs | "Series elastic actuator and Harmonic Drive", "High-resolution force sensing embedded at each joint"
- S5 | https://fab.cba.mit.edu/classes/865.15/classes/measurement/stiffness-isnt-everything.pdf | Pratt, Williamson et al., "Stiffness Isn't Everything", paragraph after the actuator diagram | quoted sentence
- S6 | https://raw.githubusercontent.com/RethinkRobotics/baxter_common/master/baxter_description/urdf/baxter_base/baxter_base.urdf.xacro | `<dynamics>` tags | damping 0.7, friction 0.0
- S7 | https://arxiv.org/pdf/2004.14404 | section "Robot Impedance Controller" | 0.1 mm, 1 mm, 10 mm

## Commands
```bash
W=pjl/cases/two_arm_lift-R03
python3 $W/evidence/mkdiffs.py $W/evidence/diffs            # x0.25, x0.75, menagerie from full.diff
# NAME = full (--out $W/runs/flips), x0.25, x0.75, menagerie
PJL_SLOTS=6 PJL_CAP_SIM=2G python3 pjl/flip.py --out $W/runs/flips_NAME --base $W/base.diff --fix $W/evidence/diffs/NAME.diff --harmless $W/evidence/diffs/up.diff --harmless $W/evidence/diffs/down.diff --seeds 0-9 --scene "sawyer=python3 sim/tools/run.py --variant sawyer"
bash $W/evidence/integral.sh $W/evidence/integral.txt       # after the full flip test: uses its two exports; the script's comparison of hashes is with its run.json files
```
