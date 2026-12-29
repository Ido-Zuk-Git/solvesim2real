# Fix plugin-F01

## case
plugin-R01. Kept parts:
- P1: joint stiffness 4400 N m/rad on all six joints instead of 150, 150, 150, 50, 25, 10.
- P2: joint damping 40 N m s/rad on all six joints instead of 1, 1, 1, 0.8, 0.8, 1.

The human's base decision: BASE yes. The fix uses the same twelve numbers as `demo.diff`, put where they belong, in RoboDojo's robot description. Since the return it also changes how the eval client commands the arm, because the new damping needs it (`## level`).
Corrected on the case's page (the three `minor:` lines of `ruling.md`, nothing else): box 1 of the roadmap says "the same controller"; the lede's sentence
about the ramp moved to the end of section 3; the reader test was run again on the final page (`runs/reader/reader-05.md` of the case: the retelling is right; the places it names were in the page the human has seen). Looked at with `render.py`.
Left as it is, because `ruling.md` does not list it as `minor:`: step 6 of the page still says that the miss comes from the swing not having died out. The Judge
found that what decides is the size of the error, which the stiffness sets. The PR text follows the Judge.

## level
The cause is two numbers in the robot description that every X5 task loads, `env/robot_manager/robot_config/x5.py` lines 42 and 43.
They hid a second fault, in `process_control_info` of `src/eval_client/eval_env.py`: the client moves the target position but sends a target speed of zero, so the damping brakes the commanded motion.
A joint then lags by damping/stiffness x speed: 0.009 s x speed with the old gains, 0.1 s x speed at joint 6 with ARX's. ARX's controller ramps from its own last command and sends the target speed (case, S1). The gains are right only together with that.
- engine: not chosen. PhysX's joint drive computes stiffness x position error + damping x speed error as documented (https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/Joints.html). It does what it is told.
- simulator core (Isaac Lab): not chosen. `ImplicitActuatorCfg` has no default stiffness; `_process_actuators_cfg` writes the robot's own value to PhysX unchanged. Nothing there is wrong.
- model defaults: **chosen**. The X5's description, in the companion repository RoboDojo. It is not a global default: it belongs to one robot, and the only other robot of the benchmark (Franka) has its own file, which is untouched.
- the eval client: **chosen as well**, for the target speed. This is where the ramp is made, so its speed is known only here. The robot manager already passes a `velocity` on to PhysX (`control_robot`), and planned motions already fill it.
- wrist gains other than ARX's (less damping), to hide the lag: not chosen. They would have no source, and would leave the wrist with less damping than the real one.
- special case (a task's own gains): not chosen. The arm is the same in every task, so the plug task alone with other gains would describe two different arms.

**Which gains.** The results in this table were made with the gains alone, on the client's old ramp. The gains of RoboDojo's own real arms are not published, so this is a choice, and the maintainers can overrule it with their own numbers.

| set | stiffness, joints 1-6 | damping, joints 1-6 | plug task with it | for and against |
|---|---|---|---|---|
| ARX's library (shipped here) | 150,150,150,50,25,10 | 1,1,1,0.8,0.8,1 | fails 10 of 10 (case) and 14 of 14 (Judge); with the target speed too, 10 of 10 (`evidence/flips.md`) | what the maker's position control sends; read from its binary, not from a document |
| ARX's newer library V2.1.5 | 150,150,150,50,10,10 | 1,1,1,1,1,1 | fails 3 of 3 (seeds 0, 1, 3; `flip.py --push arx_v2=evidence/arx_v2.diff`, `runs/arx_v2/pushes.md`) | the same maker; differs at joints 4 (damping) and 5 only |
| arx5-sdk, Cartesian mode | 200,200,200,120,80,60 | 5,5,5,1,1,1 | fails 3 of 3 (case) | open source and readable; a third party's choice |
| arx5-sdk, joint mode | 80,70,70,30,30,20 | 2,2,2,1,1,0.7 | fails 7 of 10 (case) | as above, softer |
| largest pair of the arx5-sdk | 500 on all | 5 on all | fails 1 of 5 (case) | no known controller uses it |

ARX's set is shipped because it comes from the maker of the arm, both of its libraries agree at the shoulder and elbow, where the error arises, and the human accepted it as the base.
The strongest argument against it: 500 and 5 would let the task mostly succeed, so whoever runs the real arm that stiff should enter that.
Two limits of the description remain with any set: the model has no joint friction, and its armature (0.01 kg m2) has no source either. Both affect how long the arm swings. They are not changed here.

## patch
Branch `pjl/plugin-F01` in `pjl/fixes/runs/RoboDojo`, commit 270a7b4b2fbc6a66b815ad08910c1e09598f3851, based on the pinned commit c178b386181aba4caeed02c4b64d7df7d8401a38, which is still the upstream head.
The commit has a placeholder identity (`placeholder <placeholder@localhost>`): the orchestrator sets the real author before anything is pushed. This is `send.diff`; the changes of `control_manager.py` and `eval_env.py` are new since the return (text and file names below call the version before it, with the gains only, the first version):
```diff
diff --git a/env/robot_manager/control_manager.py b/env/robot_manager/control_manager.py
index 200c438..b544c6f 100644
--- a/env/robot_manager/control_manager.py
+++ b/env/robot_manager/control_manager.py
@@ -108,7 +108,8 @@ class ControlManager:  # Control sequences for all environments
         obs_list = self.robot_manager.get_robot_obs_name()
         for key in obs_list:
             if meta_ctrl_dict[key] is None:
-                meta_ctrl_dict[key] = self.prev_control[env_idx][key]
+                # Hold the last position at rest; its velocity belonged to the ramp that led there.
+                meta_ctrl_dict[key] = {**self.prev_control[env_idx][key], "velocity": 0}
         return MetaControl(meta_ctrl_dict)
 
     def get_empty(self, env_idx_list=None):
diff --git a/env/robot_manager/robot_config/x5.py b/env/robot_manager/robot_config/x5.py
index 7fb65da..91822d0 100644
--- a/env/robot_manager/robot_config/x5.py
+++ b/env/robot_manager/robot_config/x5.py
@@ -39,8 +39,9 @@ def get_robot_config():
                 joint_names_expr=["joint[1-6]"],
                 effort_limit_sim=100.0,
                 velocity_limit_sim=5.0,
-                stiffness=4400.0,
-                damping=40.0,
+                # Position-control gains (N m/rad, N m s/rad) that ARX's own X5 library sends to the real motors.
+                stiffness={"joint[1-3]": 150.0, "joint4": 50.0, "joint5": 25.0, "joint6": 10.0},
+                damping={"joint[1-3]": 1.0, "joint[45]": 0.8, "joint6": 1.0},
                 armature=0.01,
             ),
             "gripper": ImplicitActuatorCfg(
diff --git a/src/eval_client/eval_env.py b/src/eval_client/eval_env.py
index 202eb5f..f8069ba 100644
--- a/src/eval_client/eval_env.py
+++ b/src/eval_client/eval_env.py
@@ -558,9 +558,11 @@ def create_eval_env(config, app, resume_state=None, **kwargs):
             (deep copies of the input), then overwrites arm/gripper positions
             frame by frame:
 
-            - First 80% (floor) steps: linear interpolation from the current
-                arm state or previously committed gripper command to the target.
+            - First 80% (floor) steps: linear interpolation from the previously
+                committed arm or gripper command to the target.
             - Last 20% steps: hold the target state.
+            - Arm joints also get the speed of this interpolation as velocity
+                target, and zero while the target is held.
 
             Notes:
             - Arm joints are interpolated in joint space.
@@ -571,8 +573,8 @@ def create_eval_env(config, app, resume_state=None, **kwargs):
 
             Args:
                     control_info: One-step target control dict for a single env.
-                    env_idx: Environment index used to read robot state and the
-                        previously committed gripper command.
+                    env_idx: Environment index used to read the previously
+                        committed commands.
 
             Returns:
                     List[dict]: A control sequence of length `interpolation_nums`.
@@ -594,20 +596,20 @@ def create_eval_env(config, app, resume_state=None, **kwargs):
                 key_name = self.robot_manager.process_name(robot.arm_name)
                 if key_name in control_info.keys():
                     position = control_info[key_name]["position"]
-                    current_position = self.robot_manager.get_joint(robot, env_idx_list=[env_idx])[env_idx]
-                    if current_position is not None:
-                        interp_count = int(np.floor(interpolation_nums * 0.8))
-
-                        current_arr = np.array(current_position)
-                        target_arr = np.array(position)
-
-                        for i in range(interp_count):
-                            alpha = (i + 1) / (interp_count + 1)
-                            interp_pos = (1 - alpha) * current_arr + alpha * target_arr
-                            control_info_list[i][key_name]["position"] = interp_pos.tolist()
-
-                        for i in range(interp_count, interpolation_nums):
-                            control_info_list[i][key_name]["position"] = target_arr.tolist()
+                    last_position = self.robot_manager.control_manager.prev_control[env_idx][key_name]["position"]
+                    interp_count = int(np.floor(interpolation_nums * 0.8))
+
+                    last_arr = np.array(last_position)
+                    target_arr = np.array(position)
+                    # Without the ramp's speed as target, the drive's damping brakes the commanded motion itself.
+                    ramp_velocity = (target_arr - last_arr) / ((interp_count + 1) * self.dt)
+
+                    for i in range(interpolation_nums):
+                        alpha = min((i + 1) / (interp_count + 1), 1.0)
+                        interp_pos = (1 - alpha) * last_arr + alpha * target_arr
+                        control_info_list[i][key_name]["position"] = interp_pos.tolist()
+                        velocity = ramp_velocity if i <= interp_count else np.zeros_like(ramp_velocity)
+                        control_info_list[i][key_name]["velocity"] = velocity.tolist()
 
                 key_name = self.robot_manager.process_name(robot.gripper_name)
                 if key_name in control_info.keys() and robot.ee_type == "gripper":
```
`eval_env.py`: the arm's ramp of 9 physics steps and 1 step of rest stays as it was. It starts at the last commanded angle instead of the measured one, as the gripper's ramp just below already does, and each step carries the ramp's speed, zero at rest.
`prev_control` holds the last command; the reset fills it with the measured angle (`set_robot_init_state`), so no new state is needed.
`control_manager.py`: a robot without a new command (an end-effector command that failed to solve) keeps its last command. Its target speed is now zero, as it belonged to the ramp that led there.
`fix.diff` holds a stand-in in Isaac Lab (next section), because `$RUN --diff` reaches Isaac Lab only.

## stand_in
`fix.diff` changes Isaac Lab's `articulation.py` in two places. It is for measuring only and is not sent.
- Gains: when `_process_actuators_cfg` meets a group with the joints `joint[1-6]` and stiffness 4400, it replaces the configuration by one with the gains of `send.diff`, before anything is computed from it.
- Ramp: at the same moment it wraps RoboDojo's `ControlManager.push`, through which every command goes, and there replaces the arm's ramp by the one of `send.diff`, with the same formula and the same last command.

Evidence:
- State hashes, stand-in against `send.diff` (`evidence/stand_in.md`): equal on seeds 2, 5 and 6 of the scene and in 150 steps of `insert_key`. Since the return the hashes differ from those of the case's `demo.diff`, which has the gains only, so the case's flip test was repeated with this fix (`## correctness`).
- Compiled values, made for the first version and still valid, since the gains and their code are the same (`evidence/models.md`): in `play_tic_tac_toe` (two X5 and the Franka) every compiled stiffness, damping, armature, force and speed limit is equal, after two resets.
- After a second reset in one process, state hashes cannot be compared: the unchanged benchmark, run twice with two resets, gives two different hashes as well, while with one reset it repeats bit for bit (`evidence/repeat.md`, first version).
- Where the two could differ: another robot. The stand-in's condition is true for the X5 only (`grep` finds `joint[1-6]` in no other robot of RoboDojo or of the Isaac Lab fork). The wrapped ramp is then used for every arm that a policy moves; in RoboDojo these are X5 arms only. `self.cfg.actuators` keeps the old numbers with the stand-in; Isaac Lab reads it only here.
- A held arm: `send.diff` gives it a target speed of zero, the stand-in leaves the last one. At the benchmark's 25 Hz the ramp ends at rest, so both send zero to the X5. The Franka is held as well after its fixed motion, whose last target speed `send.diff` replaces by zero and the stand-in does not; in `play_tic_tac_toe` that line changes no bit of its motion (`## generality`), and the plug scene has no Franka.
- A command list pushed by other code than `process_control_info` would be re-ramped by the stand-in and not by `send.diff`. There is none: `grep` finds one caller of `control_manager.push`.

## upstream_status
Upstream head at fix time: c178b386181a, the pinned commit (fetched again 2026-12-29 for the return); nothing changed since. Searched RoboDojo's issues and pull requests for stiffness, damping, gains, tracking and x5.py: none is about the gains.
Isaac Lab is not changed by what is sent. 21 pull requests are open (file lists read from GitHub's API); these change a file of the fix. Each was merged with `git merge` in a scratch worktree, on the branch and on the pinned commit, as the git here is older than 2.38:
- open PR https://github.com/RoboDojo-Benchmark/RoboDojo/pull/94 (head 2884dd0d7cef) | `env/robot_manager/robot_config/x5.py` | conflicts there: it removes `velocity_limit_sim=5.0`, the line above the gains | not needed: neither adds a test. Resolved by hand (the new gains without the velocity line), the scene was run on seed 2: the same state hash as with this fix alone (d110d271a75e6edf), because no joint reaches 5 rad/s there. That pull request says it must be merged with new asset files, which were not tried.
- open PR https://github.com/RoboDojo-Benchmark/RoboDojo/pull/82 (head 8c00a6e9c951) | `src/eval_client/eval_env.py` | conflicts in that file, in `take_action_batch` and further down, but in the same files on the pinned commit without this fix; not in the lines of this fix. Its rewritten `control_robot` still passes the target speed on (read, not run) | not needed: this fix adds no test
- open PR https://github.com/RoboDojo-Benchmark/RoboDojo/pull/16 (head fe62e589b9f4) | `src/eval_client/eval_env.py` | conflicts in the same files on the pinned commit without this fix; it does not touch `process_control_info` | not needed: as above
- open PRs https://github.com/RoboDojo-Benchmark/RoboDojo/pull/92 (0a103f7669d3), https://github.com/RoboDojo-Benchmark/RoboDojo/pull/111 (1f073ca90031), https://github.com/RoboDojo-Benchmark/RoboDojo/pull/122 (d67c5631273f) | `src/eval_client/eval_env.py` | merge cleanly | not needed: they correct other things
- No other fix of this workspace is waiting.

## tests
RoboDojo has no public test suite: `git ls-files` lists no test file, and commit d86c251 keeps its tests outside the public tree. `suite.py` on both versions: `python3 pjl/suite.py --repo pjl/fixes/runs/RoboDojo --rev pjl/plugin-F01 --against c178b386181a --py $PY` ends with exit 4, "pytest itself failed", since pytest finds nothing to run ("no tests ran").
No test is added, in keeping with that. `tools/transitions.py` is the check of the new command path (`## correctness`).
`ruff check` (0.11.7) passes on the three files. `ruff format --check` passes on `x5.py` and `control_manager.py`; on `eval_env.py` it wants two changes in lines that this fix does not touch, and the same file of the pinned commit fails as well.
`task_inventory.py --check`: passes. `robodojo.sh doctor --skip-isaac --skip-conda --skip-policy`: pass 8, warn 5, fail 4, as on the pinned commit (the clone has no assets and no submodules).
Run for the first version, not again: `pre-commit run --all-files` (fails on branch and pinned commit with the same output).
Not run: `robodojo.sh eval` or `smoke` with a policy, because no policy checkpoint is set up here. End-effector actions were not run either: they need the cuRobo planner, which the scene leaves out. They go through the same ramp.

## generality
The situation is "a task moves an X5 arm". The gains are in one place (`grep -rnE "4400|stiffness"` over `env`, `env_cfg`, `src`, `task`, `utils`), and both robot settings (`env_cfg/robot/dual_x5.yml`, `dual_x5_and_franka_competition.yml`) load the X5 from it. So the fix reaches **all 54 tasks**, every one of which uses two X5 arms, and it needs no option.
The ramp is in one place too (`process_control_info`), through which every command of a policy goes, joint or end-effector, in every task.
Where the situation does not occur: the Franka, which three tasks have as a second robot (`imitate_sorting_sequence`, `make_kong`, `play_tic_tac_toe`). Its file is untouched, its fixed motion does not go through the changed ramp and carries its own target speed as before (only when that motion is over and the arm is held is its target speed now zero); its compiled gains, armature and limits are the same number for number.
In `play_tic_tac_toe` its joints are bit-identical to the old version for the first 3.68 s, until it starts to move (`tools/franka.py`, `evidence/franka.txt`). After that they are not: the task starts the Franka's fixed motion when the X5 arms are back at their start, and with the new gains that is 20 physics steps (0.08 s) earlier. With the start aligned, its motion is the same within 2.1e-5 rad (it moves up to 0.96 rad); 417 of 1600 steps are bit-identical. The two changes in the client do not touch it: the hash of its whole motion (b2fa930d545d) is the one of the version with the gains alone.
An X5-free scene to compare does not exist in RoboDojo.
The parameter rule: this is no global default but one robot's description; it takes effect by itself; the value was wrong for this robot in every task, because the motor command ends at 500.

**What it does to other tasks**, as far as it was measured (eight of 54 tasks, one demonstration each; no trained policy was run):

1. *The wrist* (the Reviewer's test and runs, `runs/review/own/`; the columns "measured angle" and "this fix" are new, `tools/wrist.sh`). Largest |angle - command| at the end of a 0.04 s command, in rad, in the first 150 steps of demonstration 0 of two tasks that turn the wrist (`evidence/wrist.md`):

| task, arm | joint | old version | gains only | gains + ramp from last command, speed 0 | gains + ramp from measured angle + its speed | this fix | as ARX drives it |
|---|---|---|---|---|---|---|---|
| insert_key right | 1 | 0.008 | 0.047 | 0.037 | 0.046 | 0.035 | 0.035 |
| insert_key right | 2 | 0.018 | 0.054 | 0.050 | 0.039 | 0.048 | 0.048 |
| insert_key right | 3 | 0.015 | 0.034 | 0.031 | 0.040 | 0.032 | 0.030 |
| insert_key right | 4 | 0.015 | 0.050 | 0.035 | 0.035 | 0.040 | 0.038 |
| insert_key right | 5 | 0.002 | 0.067 | 0.057 | 0.049 | 0.058 | 0.057 |
| insert_key right | 6 | 0.050 | 0.577 | 0.407 | 0.012 | 0.020 | 0.019 |
| insert_key left | 1 | 0.004 | 0.027 | 0.028 | 0.030 | 0.026 | 0.026 |
| insert_key left | 2 | 0.018 | 0.029 | 0.017 | 0.027 | 0.018 | 0.017 |
| insert_key left | 3 | 0.007 | 0.018 | 0.014 | 0.017 | 0.014 | 0.011 |
| insert_key left | 4 | 0.024 | 0.077 | 0.047 | 0.013 | 0.012 | 0.008 |
| insert_key left | 5 | 0.014 | 0.109 | 0.068 | 0.007 | 0.008 | 0.008 |
| insert_key left | 6 | 0.016 | 0.385 | 0.254 | 0.004 | 0.011 | 0.011 |
| play_Xylophone left | 1 | 0.009 | 0.057 | 0.048 | - | 0.042 | 0.044 |
| play_Xylophone left | 2 | 0.044 | 0.078 | 0.080 | - | 0.079 | 0.080 |
| play_Xylophone left | 3 | 0.020 | 0.047 | 0.042 | - | 0.043 | 0.041 |
| play_Xylophone left | 4 | 0.026 | 0.075 | 0.060 | - | 0.040 | 0.040 |
| play_Xylophone left | 5 | 0.011 | 0.090 | 0.063 | - | 0.027 | 0.026 |
| play_Xylophone left | 6 | 0.012 | 0.280 | 0.183 | - | 0.011 | 0.010 |

An arm run as ARX's controller runs it (its gains, a ramp from the last command over the whole 0.04 s, target speed; the Reviewer's `send_lastff`) has 0.019, 0.011 and 0.010 rad at joint 6. This fix has 0.020, 0.011 and 0.011, on the client's own ramp of 9 steps and 1 of rest. The two runs of this fix were made before the line for a held arm was added; `insert_key` was run again with the final version and gives the same state hash, `play_Xylophone` was not run again. So the wrist now follows as on the real arm's controller, and closer than with the old gains. What stays is the lag of joints 1 to 5, which the stiffness causes.

2. *Published demonstrations.* 200 steps of demonstration 0 of six tasks, replayed with the old version and with the fix (`tools/replays.sh`, `evidence/replays.md`). Distance between the hand and where the recorded command puts it, at the end of each 0.04 s command. The objects do not lie as in the recording, so contacts differ and success is not counted. Compared with the gains alone, 5 % of the moving hands' commands ended more than 8 to 27 mm off (range over the hands and tasks) and now 7 to 25 mm; before any fix 1 to 4 mm.

| task | gains | hand error at the end of a command, left: median / 95 % / max (mm) | right | largest joint error, left (rad) | support arm (Franka) hash | physics errors |
|---|---|---|---|---|---|---|
| insert_tubes | new | 2.7 / 24.6 / 34.9 | 0.2 / 10.9 / 18.0 | [0.0117, 0.0758, 0.0394, 0.0405, 0.0248, 0.0215] | - | 0 |
| insert_tubes | old | 0.1 / 3.4 / 21.3 | 0.0 / 2.2 / 2.8 | [0.0066, 0.0462, 0.0161, 0.028, 0.0033, 0.0008] | - | 0 |
| play_tic_tac_toe | new | 1.1 / 12.4 / 30.4 | 0.0 / 0.0 / 0.0 | [0.019, 0.0552, 0.0381, 0.0375, 0.0087, 0.0027] | b2fa930d545d | 0 |
| play_tic_tac_toe | old | 0.0 / 3.8 / 4.3 | 0.0 / 0.0 / 0.0 | [0.0077, 0.0184, 0.0158, 0.0133, 0.002, 0.0034] | 7e1ace42ffa0 | 0 |
| plug_in_charger | new | 2.7 / 11.1 / 19.7 | 2.4 / 8.0 / 11.6 | [0.0236, 0.0395, 0.0271, 0.0139, 0.0144, 0.0053] | - | 0 |
| plug_in_charger | old | 0.0 / 2.9 / 3.4 | 0.0 / 2.6 / 3.3 | [0.0044, 0.0175, 0.0145, 0.0174, 0.0143, 0.0085] | - | 0 |
| push_T | new | 0.0 / 0.3 / 0.9 | 1.7 / 7.2 / 9.9 | [0.0005, 0.0096, 0.0027, 0.0024, 0.0007, 0.0003] | - | 0 |
| push_T | old | 0.0 / 0.0 / 0.2 | 0.5 / 1.2 / 2.1 | [0.0001, 0.0024, 0.0001, 0.0018, 0.0003, 0.0003] | - | 0 |
| stack_blocks | new | 1.5 / 14.5 / 19.3 | 1.7 / 12.1 / 24.0 | [0.0423, 0.0323, 0.0192, 0.0178, 0.0195, 0.0093] | - | 0 |
| stack_blocks | old | 0.0 / 4.4 / 5.3 | 0.0 / 3.4 / 4.1 | [0.0133, 0.0185, 0.0149, 0.0131, 0.0002, 0.0158] | - | 0 |
| stack_bowls | new | 0.0 / 10.7 / 34.9 | 2.3 / 9.1 / 13.0 | [0.0231, 0.0643, 0.0622, 0.0638, 0.016, 0.0088] | - | 0 |
| stack_bowls | old | 0.0 / 2.1 / 3.3 | 0.7 / 2.9 / 3.1 | [0.0149, 0.0195, 0.0115, 0.0042, 0.0226, 0.0046] | - | 0 |

3. *A less exact task.* `stack_blocks` with a scripted controller (`tools/scripted.py`; the benchmark allows 15 to 20 mm between blocks), on the five layouts where the controller can reach the tower: 5 of 5 succeed with the fix and 5 of 5 with the old gains. In the worse of the tower's two joints the blocks end 0.8 to 2.0 mm apart with the fix; with the old gains 0.2 to 0.3 mm on four layouts and 6.1 mm on layout 7 (0.8 mm there with the fix; why was not looked into). On two more layouts (2 and 3) it failed with the old and the first version, because the tower is out of its reach; they were not run again (`evidence/stacks.md`).
4. *The plug task at half speed.* The scene's own controller with every motion and pause twice as long, which still fits into the 400 steps: with the fix it plugs in on 3 of 3 layouts (0, 2, 6; 389 steps), on two of which (2 and 6) this fix was run at normal speed and failed, and on layout 0 the gains alone failed; with the old gains on 3 of 3 (390 steps). So the task can still be solved; a policy has to give the arm time (`evidence/slow.md`).

What the maintainers must know: existing policies, demonstrations and leaderboard results were made with the old gains. A policy learned that its command is reached one step later, almost exactly; that no longer holds. Results before and after are not comparable. The PR text says so and marks the change as breaking.

## cost
`bash pjl/fixes/plugin-F01/tools/cost.sh OUTDIR` (calls `cost.py` with `send.diff` itself, not the stand-in; copy in `evidence/cost.md`):

pass: run time +0.6 % (98 % interval +0.2 to +0.9 %, limit 5 %) over 3 environments, 24 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| plug_in_charger | 4 | 13.92 | 14.00 | +0.7 % | 6059 | 6069 |
| insert_key | 4 | 14.05 | 14.17 | +0.6 % | 6058 | 6067 |
| stack_blocks | 4 | 13.51 | 13.61 | +0.3 % | 6069 | 6069 |

Each environment replays 150 steps (1500 physics steps) of a recorded demonstration, so that both sides time the same number of steps; `wall_s` is the time of those steps without the start of Isaac Sim. The scene's own command could not be used: with the fix the plug fails and the episode runs on to 400 steps, and `cost.py` stops when the step counts differ.
The bug occurs in all three; in `insert_key` the wrist turns. An environment where it does not occur does not exist in RoboDojo (every task has the X5). `play_tic_tac_toe`, which also has the Franka, was timed for the first version only (-0.1 %; the Reviewer: -0.6 %), not again, for lack of time; the changed lines do the same work per command there.
The change adds one array division and one list per physics step and arm in Python, and saves one read of the joint angles per command; PhysX's drive has the same terms with other numbers.
Nothing stayed open. The cost is small but there: the interval does not reach zero. Peak main memory of the process is 0 to 10 MB higher in the medians; single runs of one side differ by up to 71 MB, so this is noise. GPU memory of PhysX (heap) is the same.

## correctness
- **Key measurement**, seed 2, `$RUN --seed 2 --base none --companion-diff send.diff`, then `page_data.py` of the case (`evidence/key.json`): the plug fails. The prongs reach the strip 3.35 mm from the outlet's middle at 6.22 s, 0.04 mm as is; largest error of joint 2 in the second before: 0.036 rad, 0.002 as is (every physics step counted; the case gives 0.001 at the ends of the commands). With the gains alone (`demo.diff`, and the page of the case) the miss was 9.26 mm: the target speed makes it smaller, and still 7 times the slot's widest play of 0.50 mm.
- **Flips, this fix** (`flip.py`, the case's seeds, `evidence/flips.md`): seeds 2, 5, 6, 10, 11, 16, 19, 21, 23, 27: 10 of 10 results change (10 success to failure, 0 failure to success); a harmless change (the old gains 5 % up and down) flips 0 of 20. The ten runs with the fix are new; the as-is and harmless runs are the case's, from the cache. They were made with `fix.diff`, before the line for a held arm was added to `send.diff`; equal hashes since then are in `## stand_in`.
- **Flips, the gains alone** (`demo.diff`). The case: 10 of 10 results change (10 success to failure, 0 failure to success), harmless change 0 of 20. The Judge's, on other seeds: 14 of 14 (14 success to failure, 0 failure to success), harmless 0 of 28. The Judge's 14 were not run again with this fix; on seeds 4, 9 and 12 the Judge had run nearly the same command path (ramp from the last command, with target speed): 3 of 3 fail.
- **The right quantity and unit.** The compiled drives are force drives on all arm joints (read from the stage, `drives` in `runs/models/send/run.json`), and PhysX documents their stiffness as N m/rad and damping as N m/(rad/s) (https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/Articulations.html). `joint[45]` and `joint[1-3]` match each joint once; the compiled values are in `evidence/models.md`.
- **Physics.** Joint 2, inertia 0.263 kg m2: frequency 3.8 Hz, damping ratio 0.08, an error falls to 37 % in 0.53 s (case, `joint_response.txt`). The drive's torque is stiffness x (target - angle) + damping x (target speed - speed); with the target speed the second term damps only the deviation from the commanded motion. Measured after sudden stops of recorded commands (`tools/after_stop.py`, `evidence/after_stop.md`):

| task | gains | stops | largest joint error after 0.04 s: median (rad) | 0.12 s | 0.2 s | 0.4 s |
|---|---|---|---|---|---|---|
| insert_tubes | old | 3 | 0.0020 | 0.0000 | 0.0000 | 0.0000 |
| insert_tubes | new | 3 | 0.0148 | 0.0091 | 0.0071 | 0.0018 |
| play_tic_tac_toe | old | 1 | 0.0013 | 0.0000 | 0.0000 | 0.0001 |
| play_tic_tac_toe | new | 1 | 0.0053 | 0.0057 | 0.0051 | 0.0049 |
| plug_in_charger | old | 3 | 0.0016 | 0.0000 | 0.0000 | 0.0000 |
| plug_in_charger | new | 3 | 0.0105 | 0.0068 | 0.0117 | 0.0062 |
| push_T | old | 0 | - | - | - | - |
| push_T | new | 0 | - | - | - | - |
| stack_blocks | old | 4 | 0.0017 | 0.0000 | 0.0000 | 0.0000 |
| stack_blocks | new | 4 | 0.0082 | 0.0062 | 0.0038 | 0.0029 |
| stack_bowls | old | 0 | - | - | - | - |
| stack_bowls | new | 0 | - | - | - | - |

- **New behaviour, and whether it is real.** The arm lags and swings. That a real X5 with these gains lags is what the case shows. How long it swings is less certain: the model has no joint friction and its armature has no source, so the real arm may calm down sooner. Friction of 0.3 N m on every joint did not change the result of the plug task (3 of 3 still fail, on both ramps: case and Judge). The recorded real arms move little after a stop: at most 0.007 rad of swing is left in the 0.6 s that start 0.3 s after it (`tools/real_stops.py`, `evidence/real_stops.txt`). That hints at more damping than 1 N m s/rad gives, but it does not prove it, because the operator's command is unknown: in these recordings the action column is a copy of the next measured angle. Neither lag nor gains can be read from them.
- **Every transition of the command path** (`tools/transitions.py`, `evidence/transitions.md`; joints 2 and 6 at 1 and 2 rad/s): largest error at the end of a command, at 25 Hz, for joints 2 / 6 in rad:

| transition | old version | gains only | this fix |
|---|---|---|---|
| first command after a reset | 0.005 / 0.010 | 0.018 / 0.069 | 0.012 / 0.012 |
| moving up, moving down | 0.005 / 0.012 | 0.018 / 0.295 | 0.012 / 0.013 |
| stop | 0.001 / 0.002 | 0.017 / 0.231 | 0.018 / 0.018 |
| reversal | 0.005 / 0.012 | 0.033 / 0.159 | 0.029 / 0.028 |
| command missing after a move | 0.000 / 0.000 | 0.018 / 0.147 | 0.017 / 0.016 |
| moving under a load of 3 / 0.2 N m | 0.006 / 0.012 | 0.050 / 0.257 | 0.032 / 0.033 |
| at rest under that load, end | 0.001 / 0.000 | 0.033 / 0.033 | 0.020 / 0.020 |

  The error at rest under load is load / stiffness (3/150 and 0.2/10), as it should be; with the gains alone it was larger, because the ramp began at the angle to which the arm had given way. After every stop the error goes to zero (at most 0.0003 rad after 1.2 s without load). At 12.5 and 50 Hz the picture is the same. The command that goes missing was found to matter at 50 Hz, where the ramp has no step of rest: held with the ramp's last target speed, joint 6 stayed 0.196 rad away. `control_manager.py` therefore holds an arm at rest; with it nothing is left at any of the three rates, and at 25 and 12.5 Hz all numbers are identical with and without that line.
  The swing after a stop is not smaller than with the gains alone at joint 2: the gains cause it, not the ramp.
- **Other quantities.** No PhysX error in any run of this fix; GPU heap unchanged (1876395518 bytes). No layout was reported as unstable. The hands' return to the start pose is judged at 150 mm and 20 degrees, far above the new lag.
- No delay or rate limit is added. The ramp was there; its start and its target speed change.

## interactions
No fix has been approved before this one. With `--base pjl/fixes/plugin-F01/current.diff`, seed 2: `current.diff` is byte-identical to `fix.diff`, because `base.diff` is empty, so this is the run of `fix.diff` in `## stand_in`: state hash d110d271a75e6edf, as with `send.diff`; the plug fails, with the numbers of `evidence/key.json`.

## video
`evidence/key.mp4`, as is | fixed, made with `send.diff` itself; seed, camera and time window of the case:
```bash
$RUN --seed 2 --out pjl/fixes/plugin-F01/runs/ret/key/final_2 --base none --companion-diff pjl/fixes/plugin-F01/send.diff
$VIDEO pjl/cases/plugin-R01/runs/as_is pjl/fixes/plugin-F01/runs/ret/key/final_2 --out pjl/fixes/plugin-F01/evidence/key.mp4 --cam outlet --t0 5.9 --t1 7.3 --slow 4 --labels "as is" "fixed"
```
5.64 s, 1280x480, H.264, 0.26 MB. At 6.40 s the prongs are in the slots on the left; on the right they struck the strip beside the slots at 6.22 s, and the charger stands tilted above the strip.

## balance
Two values become per-joint tables, with one comment line that says where they come from. The arm's ramp in the eval client is rewritten in place, 14 lines before and after. One line in the control manager holds an arm at rest. No option, flag or condition; one path is gone (the ramp from the measured angle and its `None` check).
- Per-joint values are needed: the maker uses four different stiffnesses, and one number for all joints would be wrong for the wrist or the shoulder.
- Both gains are changed. The Judge measured each alone: the stiffness decides the result (3 of 3 fail), the damping alone changes none (0 of 3), but the new stiffness with the old damping gives an arm that creeps and ends 0.2 to 0.6 m from the outlet, which is no real arm either.
- The target speed is needed: without it joint 6 lags 0.577 rad in `insert_key` instead of 0.020 (`evidence/wrist.md`).
- The start from the last command is needed too. A ramp from the measured angle with target speed gives a small lag as well (0.012 rad in the same run), but for the wrong reason: the target speed then contains the joint's own error, and the drive acts stiffer than its gains. Under a steady 0.2 N m joint 6 gives way by 0.0065 rad, as at 31 N m/rad; with the fix by 0.0200 rad, which is 0.2 N m / 10 N m/rad. The old ramp (measured angle, speed zero) errs the other way, 0.0329 rad (`evidence/transitions.md`).
- The held arm at rest is needed at 50 Hz and above, where the ramp has no step of rest: without this line joint 6 stayed 0.196 rad from its last command after a move at 2 rad/s (`evidence/transitions_before_hold.json`), with it the error goes to zero. At the shipped 25 Hz it changes nothing for the X5. The rate is a setting of the environment (`collect_freq`), and the fix would otherwise bring in this error.
- Not added: an option to choose between gain sets. It would keep two different arms in one benchmark and has no measured need; who has other gains changes the two lines.
- Left out although related: friction, armature, torque limits. Each needs its own source and test.

## pr_text
[BREAKING][Env] fix: drive the X5 arm like ARX's own controller

## Summary

The X5's six arm joints have stiffness 4400 N m/rad and damping 40 N m s/rad (`env/robot_manager/robot_config/x5.py`), without a source. The real arm runs far softer:

| | stiffness, joints 1-6 | damping, joints 1-6 |
|---|---|---|
| now | 4400 on all | 40 on all |
| ARX's X5 library (used here) | 150, 150, 150, 50, 25, 10 | 1, 1, 1, 0.8, 0.8, 1 |
| ARX's newer library, V2.1.5 | 150, 150, 150, 50, 10, 10 | 1 on all |
| arx5-sdk (Stanford), Cartesian mode | 200, 200, 200, 120, 80, 60 | 5, 5, 5, 1, 1, 1 |

The motors' command carries a stiffness of 500 at most (Damiao DM-J4310 manual, and the clamp in both libraries), so 4400 cannot be set on the real arm. The simulated arm therefore follows its targets with almost no lag, and a policy can rely on a precision the real arm does not have.

This PR makes two changes, which belong together:

1. **Gains** (`x5.py`): the values that ARX's library sends, per joint. The Franka's file is unchanged.
2. **Target speed** (`process_control_info` in `eval_env.py`): the client moved the target position but sent a target speed of zero, so the damping braked the commanded motion itself. With the old gains this hardly showed; with the new ones the wrist would lag by 0.1 s times its speed. The arm's ramp now starts at the last command, as the gripper's already does, and sends the ramp's speed, as ARX's library does. An arm without a new command (a failed end-effector solve) holds its last position with a target speed of zero (`control_manager.py`).

Largest distance of joint 6 from its command at the end of a 0.04 s command, first 150 steps of one published demonstration:

| | now | new gains only | this PR |
|---|---|---|---|
| `insert_key`, right arm | 0.050 rad | 0.577 rad | 0.020 rad |
| `insert_key`, left arm | 0.016 rad | 0.385 rad | 0.011 rad |
| `play_Xylophone`, left arm | 0.012 rad | 0.280 rad | 0.011 rad |

What stays is the lag that the softer stiffness causes, mostly in the shoulder and elbow: up to 0.079 rad at joint 2 in the same runs, against 0.044 rad now.

The softer wrist also gives way more in contact. In a replayed `hang_mugs` demonstration, where the hand presses on something, joint 6 is pushed 0.16 rad off its command, against 0.014 rad now; with the old gains the shoulder gave way there instead (0.11 rad).

**What changes in `plug_in_charger`.** A scripted controller that plugs the charger in on every layout tried with the old gains misses the outlet with the new ones. In the layout we looked at closely the plug reaches the strip 3.4 mm beside the outlet's middle instead of 0.04 mm (9.3 mm with the new gains only). Three tests, each with a control that moves the old gains by 5 % up and down:

- this PR: 10 of 10 layouts change (10 success to failure, 0 failure to success); control: 0 of 20
- the new gains only, same layouts: 10 of 10 change (10 success to failure, 0 failure to success); control: 0 of 20
- the new gains only, 14 other layouts: 14 of 14 change (14 success to failure, 0 failure to success); control: 0 of 28

**This is a breaking change for every task**, because all of them use this arm:

- Existing policies, demonstrations and leaderboard results were made with the old gains. Results before and after this change are not comparable; I suggest a new benchmark version and running the baselines again.
- The published demonstrations store as the action the angle that the stiff arm reached one step later. Replaying the first 200 steps of one demonstration in each of six tasks, the moving hand ends 5 % of the commands more than 7 to 25 mm from where they put it (range over hands and tasks), against 1 to 4 mm before. Demonstrations would have to be recorded again, or at least replayed and checked.
- The tasks stay solvable: the same scripted controller at half speed plugs the charger in on 3 of 3 layouts with this PR, and a scripted `stack_blocks` succeeds before and after on every layout it can reach (5 of 5), with the blocks 0.8 to 2.0 mm off instead of 0.2 to 0.3 mm on four of them (6.1 mm on the fifth).

**Please check the numbers against your own arms.** I could not find the gains of RoboDojo's real X5s. If you run other gains, those are the right values here. The choice matters: with 500 and 5 on every joint, 4 of 5 layouts of `plug_in_charger` still succeed; with the softer joint-mode gains of the arx5-sdk, 3 of 10 do (both measured with the old target speed of zero). ARX's values were read from its compiled library (`libarx_x5_src.so`, ARXroboticsX/beta 99d786a), not from a document, and the unit for joints 1-3 is inferred.

Not changed here: joint friction (the model has none, so the real arm may stop swinging sooner than the simulated one) and the armature of 0.01 kg m² (no source found).

The ramp's length is unchanged (9 of 10 physics steps, then one of rest at 25 Hz).

## Related issues

Conflicts with #94, which removes the line `velocity_limit_sim=5.0` right above the gains. The two are independent: whichever is merged second keeps the new gains and drops the `velocity_limit_sim` line.

#82 and #16 also change `eval_env.py` and already conflict with `main` there, in other lines than these; whoever rebases them keeps `process_control_info` as it is here. #92, #111 and #122 change that file too and merge cleanly.

## Type of change

- [ ] Bug fix (non-breaking)
- [x] Breaking change _(describe migration impact in Summary)_

## How did you test this change?

**Commands**

```bash
ruff check env/robot_manager/robot_config/x5.py env/robot_manager/control_manager.py src/eval_client/eval_env.py && ruff format --check env/robot_manager
python scripts/internal/task_inventory.py --format json --check
bash scripts/robodojo.sh doctor --skip-isaac --skip-conda --skip-policy
```

**Result**

The three checks give the same result as on `main`. `ruff format` wants two changes in `eval_env.py`, in lines this PR does not touch, and on `main` as well. End-effector actions were not run; they go through the same ramp. The runs above use `EvalEnv` with `arx_x5`, one environment, GPU PhysX, and a scripted controller or recorded actions instead of a policy server, so there is no `_result.json`; no policy was evaluated. Step time: +0.6 % (98 % interval +0.2 to +0.9 %, 12 alternating pairs over three tasks).

## Checklist

- [x] Title and commits follow `[Scope] type: description`
- [ ] `pre-commit run --all-files --show-diff-on-failure` passes (`ruff check` passes for the three files; on `main` the command already fails)
- [x] No debug leftovers (`print`, `breakpoint`, commented-out code)
- [x] Test section above is filled in

## review_answers
1 | Changed the fix: the eval client now ramps the arm from its last command and sends the ramp's speed as target speed, as ARX's controller does. Joint 6 lags 0.020, 0.011 and 0.011 rad (`insert_key` right and left, `play_Xylophone` left) instead of 0.577, 0.385 and 0.280 with the gains alone, 0.050, 0.016 and 0.012 before any fix, and 0.019, 0.011 and 0.010 in your run of an arm driven as ARX drives it. Repeated: key measurement, flip test, stand-in, transitions (both directions, first command after a reset, under load, three control rates), replays, open pull requests, cost | `send.diff`, `evidence/wrist.md`, `evidence/key.json`, `evidence/flips.md`, `evidence/stand_in.md`, `evidence/transitions.md`, `evidence/replays.md`, `evidence/cost.md`; `## upstream_status`
2 | The understated sentences are gone. `fix.md` and the PR text give joint 6 in radians for both tasks, before, with the gains alone and with the fix, and the lag that stays at joint 2 | `## generality` item 1, `## pr_text`, `evidence/wrist.md`
