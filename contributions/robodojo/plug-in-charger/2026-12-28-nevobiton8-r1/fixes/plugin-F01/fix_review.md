# Fix review plugin-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | One robot file and one ramp function serve all 54 tasks; the Franka's file and motion path are untouched. In hang_mugs, which the Corrector did not run, the freely moving arm stays within 0.028 rad of its command (old gains 0.023); larger errors come only where the hand pushes on something | runs/review/final/mugs_t-*/err.npz; runs/review/final/mugs.py; send.diff |
| F2 | yes | My own full cost run of send.diff: pass, -0.5 % (98 % interval -0.8 to +0.6 %, limit 5 %), nothing open, with play_tic_tac_toe (which has the Franka) and play_Xylophone as my own environments; the Corrector's: +0.6 % (+0.2 to +0.9 %); memory unchanged | runs/review/final/cost/cost.md; evidence/cost.md |
| F3 | yes | The gains are corrected in the X5's description and the missing target speed where the ramp is made; Isaac Lab and PhysX apply both as documented (measured stiffness 150.5, 150.4, 150.1, 50, 25.1, 10 N m/rad); no global default is touched | runs/review/final/xyl-send/run.json; fix.md, level |
| F4 | yes | The wrist now follows as on an arm driven like ARX's (joint 6: 0.011 rad in play_Xylophone, 0.280 with the gains alone); the plug still fails on seeds 2, 9 and 25; the new paths hold with two environments, a second reset and failed end-effector commands; the stand-in gives equal hashes in every pair I ran; the PR text gives all flip counts | runs/review/final/; evidence/wrist.md |
| F5 | yes | Two tables of gains, a ramp rewritten in place and one line for a held arm; no option or flag. Each part has a measured need: without the target speed joint 6 lags 0.577 rad, and without the held-arm line it rests 0.196 rad off at 50 Hz | send.diff; evidence/transitions.md; evidence/transitions_before_hold.json |

## outcome
approve
returned before: yes

## points
1. The wrist lagged far more than on an arm run by ARX's controller, because the client sent its damping with a target speed of zero. The client now ramps from the last command and sends the ramp's speed. play_Xylophone run again by me with the final patch: 0.0109 rad at joint 6, the same state hash as the Corrector's run. For insert_key I read the Corrector's raw runs (0.0196 and 0.0112 rad), with equal hashes for the stand-in and send.diff. In hang_mugs the fix and an arm driven like ARX's show the same pattern, in free motion and in contact | answered
2. fix.md and the PR text understated the lag. Both now give joint 6 in radians for insert_key and play_Xylophone (before, gains alone, this fix) and the lag that stays at joint 2 (0.079 rad against 0.044); the figures agree with the raw runs | answered

## remarks
- It is a breaking change for all 54 tasks: published policies, demonstrations and scores were made with the old gains. No trained policy was run, by the Corrector or by me. The PR text says so.
- The gains of RoboDojo's own real arms are still unknown; with 500 and 5 on every joint 4 of 5 layouts of the plug task succeed. The PR text asks the maintainers to check.
- In contact the arm now gives way at the wrist: in hang_mugs joint 6 is pushed 0.16 rad off where the hand presses on something, 0.014 rad with the old gains, which gave way at the shoulder instead (0.11 rad). This follows from the softer wrist. The PR text speaks of the lag only.
- At control rates of 50 Hz and above, an environment whose episode has ended while others go on keeps its last target speed (joint 6 rested 0.095 rad off after 1 rad/s). Its result is already recorded by then, and at the shipped 25 Hz the last speed is zero. fix.md does not name it.
- End-effector actions: I ran this path with a stand-in for the solver that succeeds or fails on demand, in two environments. The real cuRobo solver was not run by anyone.
- The Judge's 14 layouts were tested with the gains alone; with the final fix I ran two of the Judge's seeds (9 and 25), and both fail. The PR text keeps the tests apart.
- It conflicts with open pull request 94, on the line above the gains; confirmed, and named in the PR text. 16 and 82 conflict with main without this fix too.
- Not repeated by me: the 10-seed flip test, the six-task replays, the half-speed runs, stack_blocks, the transition table, the merged run with pull request 94, and the first review's check of the case page. RoboDojo has no public tests.

## checks_run
```bash
git -C pjl/fixes/runs/RoboDojo diff c178b386181a pjl/plugin-F01        # equals send.diff; origin/main fetched: still c178b386181a; current.diff equals fix.diff
bash pjl/fixes/plugin-F01/runs/review/final/a1.sh   # seed 2: send.diff, base.diff + fix.diff and current.diff all d110d271a75e6edf, plug fails; seeds 9 and 25: send.diff and fix.diff equal hashes, plug fails
sim/env-afca7b09d60d/bin/python pjl/cases/plugin-R01/evidence/page_data.py pjl/fixes/plugin-F01/runs/review/key_asis pjl/fixes/plugin-F01/runs/review/final/key_send pjl/fixes/plugin-F01/runs/review/final/key.json   # identical to evidence/key.json
python3 pjl/fixes/plugin-F01/runs/review/final/paths_run.py pjl/fixes/plugin-F01/runs/review/final/paths_send pjl/fixes/plugin-F01/send.diff   # two environments: target speed equals the slope of the target at every step (1e-5 rad/s) while commanded; failed solve held at speed 0 at 25 and 50 Hz; after a second reset the ramp starts at the measured angle (the first try stopped on an error in my own script)
bash pjl/fixes/plugin-F01/runs/review/final/a2.sh   # play_Xylophone: send.diff and fix.diff 71ced3d3dc276e27, as the Corrector's run; hang_mugs stopped here for missing assets, fetched afterwards
bash pjl/fixes/plugin-F01/runs/review/final/a3.sh   # hang_mugs: send.diff and fix.diff both f18242ed49dc49bd
bash pjl/fixes/plugin-F01/runs/review/final/a4.sh   # hang_mugs step by step, old gains, fix, driven like ARX's: large errors only at steps 72-83 and 113-125, in all three
curl https://api.github.com/repos/RoboDojo-Benchmark/RoboDojo/pulls (and /files of each)   # 21 open; x5.py: 94; eval_env.py: 16, 82, 92, 111, 122; control_manager.py: none
git merge pr16 pr82 pr92 pr94 pr111 pr122   # each on the branch and on the pinned commit, scratch clone: as fix.md says
uvx ruff@0.11.7 check / format --diff   # check passes on the three files; format wants two changes in eval_env.py, outside the fix's lines
python3 -B scripts/internal/task_inventory.py --format json --check   # passes
python3 pjl/suite.py --repo pjl/fixes/runs/RoboDojo --rev pjl/plugin-F01 --against c178b386181a --py sim/env-afca7b09d60d/bin/python --sample 30   # exit 4: no tests exist
ffmpeg -ss 2.0 -i pjl/fixes/plugin-F01/evidence/key.mp4 -frames:v 1 pjl/fixes/plugin-F01/runs/review/final/key_frame.png   # fixed side: prongs out of the outlet; 5.64 s, 1280x480
bash pjl/fixes/plugin-F01/runs/review/final/cost.sh   # cost.py on plug_in_charger, play_tic_tac_toe, play_Xylophone: pass, -0.5 % (-0.8 to +0.6 %), 24 runs
```
