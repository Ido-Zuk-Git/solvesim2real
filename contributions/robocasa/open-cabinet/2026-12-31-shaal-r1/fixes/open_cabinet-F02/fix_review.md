# Fix review open_cabinet-F02

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | One model file serves every Panda and PandaOmron, and no other gripper uses these fingers. Low grasps of two objects the Corrector did not use there (cube and bread, 12 mm low) hold as before, 24 of 24. Eight robot and gripper pairs without this finger are bit-identical. | `runs/review/final/picks.txt`, `runs/review/final/sv_N.txt` against `runs/review/sv_O.txt` |
| F2 | yes | pass: run time -0.1 % (98 % interval -2.8 to +2.4 %, limit 5 %) over 4 environments, 38 runs, with CloseFridge, Stack and NutAssemblySquare as my choice. The Corrector's +0.4 % over seven is also a pass, for the same diff, with nothing left open. Memory is equal within 2 MB. | `runs/review/final/cost/cost.md`, `runs/cost/cost.json` |
| F3 | yes | The wrong numbers are in robosuite's own gripper file, and the fix is there. MuJoCo's convex hull of a mesh is documented behaviour, and the old contact mesh has no bend to decompose. The change in `task.py` is needed: without it a saved model does not load. | `## level` of `fix.md`, `runs/review/sources/franka_hand.xacro`, `runs/review/oldtask.txt` |
| F4 | yes | The fingers close on a table again: of the 36 nut grasps aimed 6 mm low, 33 hold (as is 35, first version 12), and on 36 new seeds 34 and 34. Key run, flips, tests, merges and saved kitchens are as `fix.md` says, and the PR text names the plate and the limit. | `runs/review/final/picks.txt`, `press.txt`, `cmp.py`, `merge.txt`, `replay.txt` |
| F5 | yes | No option or flag. The end plate is one box per finger and needed: without it the new table test fails. The simpler choice, tip friction 1, turns 5 of 6 doors I ran on the present hinges into failures; the fix turns none of these six. | `runs/review/final/newtests.txt`, `runs/review/final/mu.sh`, `evidence/without_f01.md` |

## outcome
approve
returned before: yes

## points
1. Fingers that press on a table no longer close, because the tips (friction 2) touch it instead of the metal (friction 1). Remove it with the smallest change that keeps the key measurement and the grasps, or show why not; give numbers at several heights and for another low object. | answered: a 1 mm metal plate ends each finger. Gripper alone at 20, 30 and 35 N: 20.4, 30.6 and 36.3 mm open, as is 20.0, 29.5 and 35.3, first version 78.6. The low grasps are confirmed with my own script; `fix.md` gives six heights and four objects; the PR text names the plate
2. `## video` of `fix.md` says the door shuts after the video ends; it shuts inside it. | answered: corrected, and the video was made again. My key run: 5.5 degrees at 11.5 s, 0.0 at 11.8 s
3. Add what happens with a saved RoboCasa kitchen, and name the limit without the episode's metadata in the PR text. | answered: three kitchens replay bit-identically in my own run too; the limit is in `## generality` and in the PR text under Compatibility

## remarks
- The end plate is not on the real hand. It stands out 0.5 mm and keeps the old contact with a table, because the tip's friction of 2 is too high (the case estimates 0.85) and is left as it was. The PR text says that the real hand has no such plate. A maintainer may ask why the friction is not corrected instead: see `## correctness`, "Why not simply tip friction 1".
- Pressed on a table with 40 N the fingers stick, before and after.
- The flip counts in the PR text are with the more realistic cabinet hinges of open_cabinet-F01, as it says. On RoboCasa's present hinges the fix changes 5 of 26 results, all success to failure (`evidence/without_f01.md`), and the key episode, seed 18, succeeds. The PR text does not give these numbers.
- ToolHang's frame, aimed at its body origin: 24 of 72 held as is, 9 with the fix (the Corrector's count). The nearest part of the frame is 37 mm from that aim (confirmed), so it is no proper grasp; on the frame's own handle nothing is lost.
- With open PR 893 the effect on this task is unclear; the PR text says so.
- Before sending: the commit's author is a placeholder, and the commit message and PR text end with tool credit lines. Set the author, and remove the credit lines if you do not want them.
- Not repeated here: the harmless controls of the flip test, the F01 test on top of this fix, and F01's door alone.

## checks_run
```bash
# F=pjl/fixes/open_cabinet-F02, R=$F/runs/review/final, U=pjl/fixes/runs/upstream; the first review's commands are in $F/runs/review/fix_review_first.md
python3 sim/tools/run.py --upstream   # not moved
git -C $U merge-base pjl/open_cabinet-F02 5ce6643f3092639d08f7b0f90ed1c6a84f50552c   # the pinned commit
git -C $U diff 5ce6643f pjl/open_cabinet-F02 | diff - $F/fix.diff   # identical
bash $R/a.sh   # key episode with fix.diff and with current.diff 22864736708f (failure); F01's key episode on current.diff 4ed8e175bdc8 (success); suite: 35 tests run again, no disagreement, only the 4 new tests differ
bash $R/picks.sh   # low grasps with my own script: 6 mm low, first review's 36 grasps: fix 33; new seeds: as is 34, fix 34 of 36; 8 mm low square nut, fix 8 of 12; cube and bread 12 mm low, 24 of 24 on both
bash $R/alone.sh   # press.txt: the table of fix.md confirmed; geom_rev.txt: masses unchanged, fingers symmetric, closed on nothing 0.05 mm; sv_N.txt: 8 other robot and gripper pairs identical
bash $R/replay.sh; bash $R/replayO.sh   # three saved kitchens: same hashes in old and fixed code
$PY $F/hand_shapes.py pjl/cases/open_cabinet-R02/evidence $R/hand_shapes.json as_is=$F/runs/review/key_as_is fixed=$R/key_fixed   # 24.35 and 7.87 mm on the handle, 26.4 and 42.6 N: as in fix.md
bash $R/newtests.sh   # old code 2 failed, 3 passed; first version 1 failed (table), 4 passed; fix 5 passed
gh pr list -R ARISE-Initiative/robosuite --state open --limit 300 --json number,title,files   # 855, 878, 888, 892, 893, 904 touch the gripper files; none touches task.py
bash $R/merge.sh   # same conflicts as in fix.md; merged gripper tests 11, 11, 11, 15, 12, 14 passed
bash $R/flips.sh; python3 $R/cmp.py   # fix side of all 78 seeds fresh, as is from my first review: 18 success to failure, 2 failure to success, no seed differs from evidence/flips.md
bash $R/cost.sh   # alone on the machine: pass, -0.1 %
bash $R/mu.sh   # present hinges, 6 seeds: as is 6 succeed, fix 6, tip friction 1 only 1
$PY $F/runs/ret/aim.py   # ToolHang frame aim: 37.3 mm from the frame on 12 of 12 seeds
black --check, isort --check on the three Python files   # clean
$PY $F/runs/review/door_t.py $R/key_fixed   # door 5.5 degrees at 11.5 s, 0.0 at 11.8 s
ffmpeg, frames of $F/evidence/key.mp4   # fixed side: the door is pulled shut; same camera and time window as the case
diff $F/runs/explanation.before.html pjl/cases/open_cabinet-R02/explanation.html   # only the two minor corrections
```
