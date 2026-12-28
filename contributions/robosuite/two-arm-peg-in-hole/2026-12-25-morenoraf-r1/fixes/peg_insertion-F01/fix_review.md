# Fix review peg_insertion-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | The value sits on this peg and this plate, so it applies by itself for every robot of the task, and no global default changes. The other colliding wood pairs (Stack cubes, TwoArmTransport) are left at 1 for a stated reason: their friction also sets the grip; in Stack no result flips at 0.5. A full Transport episode was not tested, as fix.md says. | runs/review/survey_*.json (13 combinations the Corrector did not run: 11 without the peg have identical friction and trajectories, 2 with it go from 1 to 0.5); press_*.json and press2_*.txt (contact limit 1.0 -> 0.5 with Baxter, IIWA, Kinova3, Sawyer+Panda); stack.json (identical to evidence/stack.json) |
| F2 | yes | My own timing passes: +0.7 % (98 % interval -6.1 to +2.9 %, limit 5 %) over 5 environments; the Corrector's gives +0.2 %. ToolHang stays open in both (median +0.6 % in mine), but the fix does not reach it: its frictions and trajectories are identical, so the work is the same. Memory shows no systematic change. | runs/review/cost/cost.md; runs/cost/cost.json (same fix.diff hash) |
| F3 | yes | The engine's default 1 and its larger-value rule are documented and meant to be overridden; the missing value belongs to the two part definitions, where their wood material is chosen. Changing every cylinder would flip a shared default without evidence. | fix.md level; cylinder.py:35-36, plate-with-hole.xml:9-12, two_arm_peg_in_hole.py:341-352; MuJoCo modeling chapter, contact parameters |
| F4 | yes | The key measurement is fixed (tip 80.06 mm deep instead of stuck 42.78 mm from the centre), sliding starts between 26 and 27 degrees as arctan 0.5 predicts, no result is lost on unused seeds, and no solver warning appears. | runs/review/contact/contact.csv (identical to evidence/contact.csv); tilt.csv; seeds/ (seeds 10-19, panda and sawyer: 14 of 20 as is by SCENE.md (not included), 20 of 20 fixed); suite.txt (30 sampled tests, none disagree); evidence/key.mp4 viewed, made from a run with this fix.diff |
| F5 | yes | Five constants and no knob, flag, gate or code path; both parts must change because the larger friction wins. | fix.diff; runs/review/branch.diff |

## outcome
approve
returned before: no

## checks_run
```bash
F=pjl/fixes/peg_insertion-F01; R=$F/runs/review; B=pjl/cases/peg_insertion-R01/base.diff    # RUN, PY as in SCENE.md (not included)
$UPSTREAM                                                          # moved: false; the branch starts at the pinned commit
git -C pjl/fixes/runs/upstream diff 5ce6643f3092 pjl/peg_insertion-F01 > $R/branch.diff    # identical to fix.diff and current.diff
bash $R/scripts/all.sh                                             # the queue; its steps are the next eight lines
$RUN --seed 3 --out $R/asis3 --base $B                             # success 0, state hash e6ab3a48..., matches the baseline
$RUN --seed 3 --out $R/fix3 --base $B --diff $F/fix.diff           # success 1, 80.06 mm deep, state hash 7da4a090..., as in fix.md
$RUN --seed 3 --out $R/cur3 --no-log --base $F/current.diff        # same state hash as fix3; no earlier approved fixes to check
$PY pjl/cases/peg_insertion-R01/evidence/contact.py $R/contact $R/asis3 $R/fix3    # identical to evidence/contact.csv apart from run names
$PY $R/scripts/env.py without|with $R/survey_SIDE.json survey      # 11 combinations without the peg unchanged; 2 with it 1 -> 0.5
$PY $R/scripts/env.py without|with $R/press_SIDE.json press        # Baxter: contact friction and largest ratio 1.0 -> 0.5; the other four never touched
$PY $F/evidence/tilt_env.py without with                           # as is slides at 46 degrees, fixed at 27; identical to evidence
python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/peg_insertion-F01 --against 5ce6643f3092 --py $PY --jobs 2 --sample 30    # changed: none; sample disagrees: none
$PY $R/scripts/press2.py without|with ROBOTS                       # IIWA, Kinova3, Sawyer+Panda: 1.0 -> 0.5; UR5e+UR5e never touched, so no evidence there
$PY $F/evidence/stack.py $R/stack.json                             # identical to evidence/stack.json: 10 of 10 succeed at 1 and at 0.5
$PY $R/scripts/side.py                                             # no warnings; solver iterations 8 -> 9; largest kinetic energy 21.81 J in both
$PY $F/runs/snippet.py                                             # the PR's snippet runs and prints 0.5 for all five geoms
black --check, isort --check (in the branch's checkout)            # both pass
GitHub search: friction, peg, plate-with-hole, CylinderObject      # 29, 14, 0, 2 results; none on this value; PR 888 touches neither file
bash $R/scripts/cost.sh                                            # pass: +0.7 % (98 % interval -6.1 to +2.9 %), 5 environments, 118 runs; open: ToolHang
```
