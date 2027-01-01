# slide_rack-R01

## id
slide_rack-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.3.1

## scene
slide_rack: RoboCasa365 SlideDishwasherRack; a Franka Panda arm on an Omron base slides the top dishwasher rack in or out

## kind
absent physics

## claim
The simulated Panda arm keeps working while its shoulder joint leans on its position limit; the real arm aborts its motion there and leaves the rack half way.

## title
The Panda arm keeps working past its joint limit, where the real arm aborts its motion

## bug_location
robosuite/robots/wheeled_robot.py:124; robosuite/robots/fixed_base_robot.py:149; robosuite/robots/robot.py:509; robosuite/models/assets/robots/panda/robot.xml:161

## bug
The arm's torques are applied without comparing the joint angles with their limits; the limit exists only as MuJoCo's stiff one-sided spring, on which the arm may lean, and `check_q_limits` is called by the Wipe task only.

## parts
none

## demo_correction
`Robot._limit_abort` (robosuite/robots/robot.py, called where the arm's torques are applied: wheeled_robot.py:127, fixed_base_robot.py:152): once a Panda joint is past its range, the arm drops the controller's torques and holds the angles it had, within the same motor limits, until reset.
Only the bug: nothing changes before the first crossing (states identical up to t = 7.50 s on seed 7; a run that never crosses keeps its result).
Only a demo: it covers the Panda only; a real fix must settle which arms, how the abort is reported to the environment, and recovery.

## evidence
- key.mp4 | video | both | Q1,Q2 | seed 7, side camera, run time 6.5-10.5 s, 2x slower: as is the arm pushes the rack in, corrected it stops at 7.50 s with the rack 204 mm out
- key_poster.png | other | both | Q1 | still of key.mp4 at run time 10.4 s, shown before the video is played
- limit.json | measurement | both | Q1,Q3 | seed 7: joint 2 past -1.7628 rad for 5.37 s; the stop gives up to 84 Nm; the motor pushes into it for 5.0 s; rack 206 mm at the crossing, 0 mm at the end (as is), 204 mm (corrected)
- guard.json | measurement | none | Q7 | seed 7 with the deoxys rule, no abort: joint 2 still passes the limit at 7.51 s (rack 206 mm out), by up to 3.7 mrad, for 2.1 s in all
- guard_curves.json | measurement | none | Q7 | the same run every 0.1 s
- limit_curves.json | measurement | both | Q1 | the same quantities every 0.1 s (data of Figures 3 and 6)
- limit.py | code | none | Q1 | makes limit.json, no_stop.json and guard.json, each with its _curves.json, from logs
- geometry.json | measurement | as-is | Q1 | joint positions, torques and what the hand touches at t = 12.0 s (Figure 1): only the dishwasher's fixed body, 38 N normal and 22 N tangential; the rack is already in
- scene_geometry.py | code | none | Q1 | makes geometry.json
- no_stop.json | measurement | none | Q7 | the stop moved out to 1.8361 rad: joint 2 goes 75 mrad past the FER limit and leans on the new stop
- no_stop_curves.json | measurement | none | Q7 | the same run every 0.1 s
- demos.json | measurement | none | Q6,Q7 | 72 of 75 recorded human demonstrations pass the limit of joint 2, all before the rack is done
- demos.py | code | none | Q6 | makes demos.json from the recorded joint positions
- flips.md | measurement | both | Q8 | flip test on unused seeds: 16 of 20 results change (16 success to failure, 0 failure to success)
- flips_pr878.md | measurement | both | Q8 | the same with open pull request 878 applied: 5 of 10 results change (5 success to failure, 0 failure to success)
- variants.md | measurement | both | Q2,Q7 | other corrections on 8 seeds of the first third: abort 5 mrad later with the stop moved out, stop moved out only, motors holding the arm inside its limits without an abort; the deoxys rule without (0 of 8 change) and with the abort (6 of 8)
- late.diff | code | none | Q7 | variant: abort at 1.7678 rad, stop at 1.8361 rad
- no_stop_nearby.diff | code | none | Q7 | variant: stop at 1.8361 rad, no abort
- wall.diff | code | none | Q7 | variant: the motors keep every joint 0.02 rad inside its range, no abort
- guard.diff | code | none | Q7 | variant, written by the Judge: the rule of deoxys (no torque towards a limit within 0.1 rad of it), no abort
- guard_abort.diff | code | none | Q7 | variant, written by the Judge: the same rule and the abort
- judge_guard.md | measurement | both | Q7 | the Judge's run of guard.diff and guard_abort.diff on 10 seeds of the last third: 0 and 8 of 10 results change
- harmless_up.diff | code | none | Q8 | range of joint 2 +5 %
- harmless_down.diff | code | none | Q8 | range of joint 2 -5 %
- base_with_pr878.diff | code | none | Q8 | pull request 878 as a base
- harmless_up_pr878.diff | code | none | Q8 | range +5 % on that base
- harmless_down_pr878.diff | code | none | Q8 | range -5 % on that base

## why_problem
As is, seed 7: joint 2 stays past its limit for 5.37 s of the last 5.45 s and the arm moves the rack from 206 mm to 0 mm in that time (limit.json).
Expected: no motion after the crossing at 7.50 s, rack left about 206 mm out; success needs at most 15.9 mm.

## why_reality
The FER's joint 2 range is -1.7628 to 1.7628 rad and violating a necessary condition is an "immediate motion abort" [S1]; "True if the robot moved past the joint limits" is an error of the robot [S2].
The authors of a torque-control test state that reaching the hardware limit "would completely stop the robot" (none of their trials reached it) [S3]; Polymetis' torque client throws an error on the measured angle already at 1.66 rad [S4], [S5]; hand-guided arms lock when a limit is exceeded [S6].

## sources
- S1 | https://frankarobotics.github.io/docs/robot_specifications.html | "Limits for Franka Emika Robot (FER)", joint-space limits; "Necessary Conditions"; Overview: "Violating any necessary condition results in an immediate motion abort"; "Limits for Franka Research 3" | joint 2: 1.7628 rad (FER), 1.8361 rad (FR3); 87 Nm
- S2 | https://raw.githubusercontent.com/frankarobotics/libfranka/main/include/franka/errors.h | comment of joint_position_limits_violation: "True if the robot moved past the joint limits." | the measured arm has its own limit error, separate from that of a commanded path
- S3 | https://arxiv.org/pdf/2610.21913 | p. 5, "Joint Position Limit Test" (joint impedance controller, K = 800, Franka arm); p. 6: "none of the trials reached the actual hardware limit, which would completely stop the robot and produce high jerks" | the authors' statement on a stop at the limit under torque control; not observed in their test
- S4 | https://raw.githubusercontent.com/facebookresearch/fairo/main/polymetis/polymetis/src/clients/franka_panda_client/franka_panda_client.cpp | checkStateLimits (measured q) and computeSafetyReflex: throws "Safety limits exceeded"; run(): then waits 1 s, calls automaticErrorRecovery and starts control again | stop on the measured angle; the driver tries to recover by itself
- S5 | https://raw.githubusercontent.com/facebookresearch/fairo/main/polymetis/polymetis/conf/robot_client/franka_hardware.yaml | limits: joint_pos_upper and joint_pos_lower, "original franka limits minus a margin", "margin: 0.1 rad" | joint 2: 1.66 rad
- S6 | https://arxiv.org/pdf/2503.16960 | p. 4, section "Discovering the robots' limits": 'freeze' response, "a sudden locking of the arm when its joint positions ... exceeded manufacturer's preset limits" | stop in guiding mode
- S7 | https://mujoco.readthedocs.io/en/3.3.1/modeling.html | "Solver parameters": reference acceleration -b v - k r, limits active when r < 0, formulas for b and k | the stop is a one-sided spring and damper
- S8 | https://github.com/frankarobotics/franka_ros/issues/69 | issue text and comments: a user can recover from the joint limit error only through Desk and by unlocking the joints; another user recovers with a message | recovery is not automatic
- S9 | https://panda-safe-hrc.readthedocs.io/en/latest/_downloads/deab6dbdb4210b88c2db1053111209f6/FrankaPandaManual.pdf | p. 42, technical data, "joint position limits": A2: -101/101 degrees | the same limit in the handbook
- S10 | https://raw.githubusercontent.com/UT-Austin-RPL/deoxys_control/main/deoxys/franka-interface/src/controllers/osc_impedance.cpp | lines 224-242 (OSC controller for the real arm, joint 2 limit 1.7628 rad): a torque towards a limit is set to zero within 0.1 rad of it | 0.1 rad
- S11 | https://arxiv.org/pdf/2307.07633 | panda-py, p. 4: "All controllers include virtual joint walls"; p. 5: "integrated joint limit avoidance using impedance control" | real controllers with a guard exist

## strongest_objection
Franka's list of necessary conditions is written for commanded angles, and for torque control it names only the torque rate [S1]. The measured arm has its own limit error [S2], and a torque driver stops on the measured angle [S4], and the authors of a torque-control test state a stop without having reached it [S3]; no source gives a tolerance.
A second one: real controllers can guard the limits. The rule of deoxys [S10] does not prevent the crossing (with the abort 6 of 8 results still change), but a stiffer wall 0.02 rad inside the range does (8 of 8 succeed, variants.md), and panda-py has such walls [S11]: an arm run that way could finish the task. What remains: the simulator's own controller has no guard, 72 of 75 demonstrations, from which models learn, pass the limit, and nothing reports it.

## flips
16 of 20 results change (16 success to failure, 0 failure to success); a harmless change flips 1 of 40: flips
pooled with slide_rack 0,1,2,7,12 and target 6,11,13 (evidence/variants.md, no harmless runs there): 23 of 28 results change (23 success to failure)
with https://github.com/ARISE-Initiative/robosuite/pull/878 applied: 5 of 10 results change (5 success to failure, 0 failure to success); a harmless change flips 1 of 20: flips

## alternatives
- intended or documented behavior | the documentation or code treats the limit as harmless | the only task that checks it (Wipe, wipe.py:734) ends the episode there; no robosuite document mentions leaning on a limit (search of docs/) | refuted
- an artifact of this scene's controller rather than the simulator | human operators stay inside the limits | demos.json: 72 of 75 recorded demonstrations pass the limit of joint 2, by up to 7.3 mrad | refuted
- the real system would do the same | a torque-controlled Panda works on at its limit | [S1], [S2]: motion abort, own error flag; [S4]: driver stops; [S6]: "sudden locking" seen on hand-guided arms; [S3]: "would completely stop the robot", stated, not reached in the test | refuted
- real controllers guard the limits themselves, so the real arm would never pass them | with the rule of deoxys [S10] joint 2 stays inside, and adding the abort changes nothing | guard.json: joint 2 still passes at 7.51 s with the rack 206 mm out; variants.md: rule alone 0 of 8 results change, rule and abort 6 of 8; judge_guard.md: 0 and 8 of 10 | refuted for this rule; a stiffer wall does avoid the limit, and real controllers with walls exist [S11] (see strongest_objection)
- the overshoot is only an artifact of MuJoCo's soft limit | with the stop moved away the joint stays near 1.7628 rad | no_stop.json: it goes 75 mrad past the limit and leans on the next stop | refuted
- the wider range of the newer arm (FR3, 1.8361 rad [S1]) would remove the problem | joint 2 stays inside 1.8361 rad | no_stop.json: minimum -1.8382 rad with the stop at 1.8361 rad | refuted
- only an abort without any tolerance flips the results | with 5 mrad of tolerance the runs succeed | variants.md, "late": 7 of 8 results change | refuted
- this scene flips at any change of the limit | the harmless changes flip as many | flips.md: 1 of 40 harmless runs change | refuted

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md (not included), ## commands
CASE=pjl/cases/slide_rack-R01
$RUN --seed 7 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 7 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$RUN --seed 7 --out $CASE/runs/no_stop --base $CASE/base.diff --diff $CASE/evidence/no_stop_nearby.diff
$RUN --seed 7 --out $CASE/runs/guard --base $CASE/base.diff --diff $CASE/evidence/guard.diff
PYTHONPATH=sim/tools/lib $PY $CASE/evidence/limit.py $CASE/evidence/limit.json $CASE/runs/as_is $CASE/runs/corrected
PYTHONPATH=sim/tools/lib $PY $CASE/evidence/limit.py $CASE/evidence/no_stop.json $CASE/runs/no_stop
PYTHONPATH=sim/tools/lib $PY $CASE/evidence/limit.py $CASE/evidence/guard.json $CASE/runs/guard
PYTHONPATH=sim/tools/lib $PY $CASE/evidence/scene_geometry.py $CASE/evidence/geometry.json $CASE/runs/as_is 12
$PY $CASE/evidence/demos.py $CASE/evidence/demos.json
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam side --t0 6.5 --t1 10.5 --slow 2 --labels "as is" "corrected"
sim/bin/ffmpeg -v error -y -ss 7.8 -i $CASE/evidence/key.mp4 -frames:v 1 $CASE/evidence/key_poster.png
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --t0 6.5 --t1 11 --labels "as is" "corrected"
python3 pjl/flip.py --out $CASE/runs/flips --fix $CASE/demo.diff --harmless $CASE/evidence/harmless_up.diff --harmless $CASE/evidence/harmless_down.diff --base $CASE/base.diff --scene "slide_rack=python3 sim/tools/run.py@3,4,5,9,10,16,17,20,23,26,33,36,37,40,42" --scene "target=python3 sim/tools/run.py --split target@0,2,7,8,14,15,19,22,25,29"
cp $CASE/runs/flips/flips.md $CASE/evidence/flips.md
python3 pjl/flip.py --out $CASE/runs/flips878 --fix $CASE/demo.diff --harmless $CASE/evidence/harmless_up_pr878.diff --harmless $CASE/evidence/harmless_down_pr878.diff --base $CASE/evidence/base_with_pr878.diff --seeds 3,4,5,9,10,16,17,20,23,26
cp $CASE/runs/flips878/flips.md $CASE/evidence/flips_pr878.md
python3 pjl/flip.py --out $CASE/runs/variants --push demo=$CASE/demo.diff --push late=$CASE/evidence/late.diff --push stop_moved_out=$CASE/evidence/no_stop_nearby.diff --push wall=$CASE/evidence/wall.diff --push guard=$CASE/evidence/guard.diff --push guard_abort=$CASE/evidence/guard_abort.diff --base $CASE/base.diff --scene "slide_rack=python3 sim/tools/run.py@0,1,2,7,12" --scene "target=python3 sim/tools/run.py --split target@6,11,13"
cp $CASE/runs/variants/pushes.md $CASE/evidence/variants.md
```
