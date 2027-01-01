# Fix review open_cabinet-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | All 1509 hinged cabinet doors of the 60 layouts, built with a style the Corrector did not use, have the spring in the right direction, the friction, the damping, the weight and every exclusion; 1504 shut from 12 degrees in 1.5 s and the other 5 are held by a floor, counter or hood. It is automatic and changes no other body or joint. | `runs/review/my_survey.py`, `runs/review/sv0.json` to `sv3.json`, `runs/review/models.txt` |
| F2 | yes | pass: run time +2.6 % (98 % interval -1.2 to +4.6 %, limit 5 %) over 3 environments, 92 runs; none left open, memory equal within 3 MB. The Corrector's own result, +0.6 %, is also a pass. | `runs/review/cost/cost.md`, `runs/cost/cost.json` |
| F3 | yes | The cause is robocasa's own cabinet model files and class, and the fix is there. The contact of door and carcass is documented engine behaviour (source S6 of the case), and a joint's stiffness cannot give a torque that falls with the angle. | `## level` of `fix.md`, `cabinet_hinge.xml`, `cabinet_single.xml`, `cabinets.py` read in full |
| F4 | yes | The key run gives the stated hashes and the door shuts; opening torque 4.01 and 1.69 N m at 4 and 20 degrees; stand-in and branch are equal on 9 new seeds and 3 new tasks; no existing test changes; all flip counts are in the PR text. Side effect, disclosed: two doors of layout 50 jam harder against the hood. | `runs/review/door_alone.txt`, `runs/review/eq/`, `runs/review/suite.txt`, `runs/review/up_*.txt`, `runs/review/overlap.txt` |
| F5 | yes | No option or flag; three spring numbers, one method for the door, six lines that add what robosuite's task drops. The type check keeps the unused motors of other fixtures off. | `send.diff` read line by line |

## outcome
approve
returned before: no

## remarks
- Layout 50: two doors overlap a stove hood by about 1 mm, as before the fix. The spring now presses them against it: opening takes 24 and 25 N m instead of 6.3 and 6.7 (repeated here). The robot may not be able to open them (not tested). The PR text says so; moving the hood is a separate change.
- The strength of the spring rests on one measured cabinet and an assumed lever arm of 0.4 m; the damping is an estimate. Every door gets the same spring, from 1.9 to 23.6 kg. Glass doors get the weight of a wooden board.
- `panel_type="no_panel"` stops with an AttributeError in the new method. It did not work before either (MuJoCo refuses the door body without mass), and no kitchen file uses it.
- The change conflicts with open PR 254 in `kitchen.py`. With both blocks kept, the 4 new tests pass (repeated here).
- Existing demonstrations no longer fit where a door is left ajar: 10 of 78 replays change result. The replay does not react, so this does not say that a policy would fail.
- Before sending: the commit's author is a placeholder, and the commit message and the PR text end with tool credit lines. Set the author, and remove the credit lines if you do not want them.
- Not repeated here: the full 78-seed flip test (9 of the 10 changed seeds were run again on both sides, and the tenth is the key run: all as stated), the Corrector's survey at seven release angles, and the ten-task random-action comparison.

## checks_run
```bash
# F=pjl/fixes/open_cabinet-F01, R=$F/runs/review, RS / O / N = exports of robosuite, pinned robocasa, fix branch
git -C pjl/fixes/runs/robocasa merge-base HEAD 8471065f52d088a0070d310c0d6ed599d099089e   # the pinned commit; ls-remote: still upstream's head
git -C pjl/fixes/runs/robocasa diff 8471065f52d088a0070d310c0d6ed599d099089e pjl/open_cabinet-F01 | diff - $F/send.diff   # identical
$F/py.sh $RS $O|$N $R/panels.py   # every panel type tried compiles with the full hinge, except no_panel, which fails on both sides
bash $R/batch1.sh   # key run 0f61ffb8bf61 (success), fixed and current 9473b39c5162 (failure), door alone as in fix.md; stand-in = branch on 9 of 9 new seeds
python3 pjl/suite.py --repo pjl/fixes/runs/robocasa --rev pjl/open_cabinet-F01 --against 8471065f52d088a0070d310c0d6ed599d099089e --py $PY --sample 30 --new tests/test_cabinet_doors.py   # no disagreement; only the 4 new tests differ (no assets there)
$F/py.sh $RS $N -m pytest -q $N/tests/test_cabinet_doors.py   # 4 passed; the same file on the pinned code: 3 failed, 1 passed
bash $R/up.sh   # four upstream test files with assets: 3 pass, 3 fail, the same on both sides
$F/runs/blackenv/bin/black --check <the three Python files>   # clean (22.10.0)
gh pr list -R robocasa/robocasa --state open --limit 200 --json number,title,files   # 206, 212, 226, 254, 255 touch kitchen.py; none touches the cabinets
git -C pjl/fixes/runs/robocasa merge-tree --write-tree --name-only pjl/open_cabinet-F01 FETCH_HEAD   # for each: 254 conflicts in kitchen.py, 212 only in other files, the rest merge
$F/py.sh $RS $R/tree254 -m pytest -q $R/tree254/tests/test_cabinet_doors.py   # 254 merged with both blocks kept: 4 passed
$F/py.sh $RS $N $R/my_survey.py $R/sv<k>.json PandaOmron <layout:style,...>   # 1509 doors, 60 kitchens: 0 without the full hinge, 5 not shut
$F/py.sh $RS $N $R/blocked11.py   # the one of the 5 without a contact when shut (layout 11) rests on a counter at 3 degrees
bash $R/models.sh   # OpenCabinet, PickPlaceCabinetToCounter, CloseCabinet with Tiago: stand-in = branch except paths and colours; no changed row outside the doors
bash $R/old.sh   # old saved model in the fixed code: same hash as in the old code; new model saved and loaded: same hash
$F/py.sh $RS $O|$N $F/overlap_open.py 50:<two doors>   # 6.3 and 6.7 N m as is, 24.2 and 25.0 N m fixed
bash $R/flips.sh   # 9 changed seeds run again on both sides: 8 success to failure, 1 failure to success, as in evidence/flips.md
python3 pjl/cost.py --out $R/cost --fix $F/fix.diff --env "scene=$F/scene_side.sh {side} {out} {seed}" --env "CloseCabinet=$F/env_side.sh {side} {out} CloseCabinet {seed} 100" --env "ResetCabinetDoors=$F/env_side.sh {side} {out} ResetCabinetDoors {seed} 100"   # alone on the machine: pass, +2.6 % (-1.2 to +4.6 %)
ffmpeg -ss 8 -i $F/evidence/key.mp4 -frames:v 1 $R/key_8.png   # as is: door open; fixed: both doors shut; labels, camera and times as in the case
```
