# Fix review open_mixer-F01

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | yes | Covers all 20 push-button models in all six tasks that load a mixer; the 5 lever models and tasks without a mixer are bit-identical. `NavigateKitchen` is now surveyed; its table reproduces, and four further seeds behave the same way | `runs/review/final/nav/navigate.md`, `runs/review/bare_lock.md`; `## generality` confirmed |
| F2 | yes | Own run on this same commit: pass, +1.9 % (98 % interval -6.4 to +3.6 %, limit 5 %) over the scene, `OpenStandMixerHead`, `NavigateKitchen` and `TurnOnSinkFaucet`; none left open; peak memory the same within 1 MB. The code has not changed since | `runs/review/cost/cost.md`; the Corrector's `runs/cost/cost.json` confirmed |
| F3 | yes | The cause is in RoboCasa's mixer class, which reads the button and drops the value; the pin is added and switched there, for every task; no engine bug, no global default touched | `stand_mixer.py`; robosuite `task.py` `merge_objects`; `## level` confirmed |
| F4 | yes | Key measurement fixed (90.6 deg as is, 0.035 deg fixed), same state hash again in the final re-run; transitions and `set_head_pos` right; no upstream test changed; both flip tests are in the PR text, which now also says that the raised head is not locked and that `NavigateKitchen` changes | `runs/review/measure.json`, `runs/review/final/`; `## pr_text` confirmed |
| F5 | yes | Three short changes, no option; each piece has a measured need (default softness: 10 of 20 heads tear loose; trigger at half travel: two buttons do not reach 0.75 at 5 N); what is left out is stated with its reason | `runs/review/bare_lock.md`, `## balance` confirmed |

## outcome
approve
returned before: yes

## points
1. The sources that the PR text cites describe two locked positions, not one. Patent US5782558: the pin engages "another recess 95 in the housing of the mixer head 12 and thereby locking the head 12 in the upright position" (also claim 2). Oster: "The head will lock into this tilt position (2). To lower the mixing head, press the tilt release button." The Judge read the same in the Smeg manual (`ruling.md`, S1). With the fix a raised head still comes down without the button (transition 2 of `evidence/environments.md`), so `CloseStandMixerHead`, `MixCakeFrosting` and `MakeCheesecakeFilling`, which ask for a closed head at the end, keep that part of the behaviour. The accepted case is about the closed head only, so modelling the raised position is not required. Required: say in `## balance` and in `## pr_text` (under "Please note") that only the closed position is locked, that real mixers of this kind also lock the raised head, which tasks that concerns, and why it is left out. If you model it instead, show every transition and the four tasks that start open again. | answered
2. `NavigateKitchen` (`kitchen_navigate.py`) also enables the stand mixer, with the head closed: the pin is there and on (seeds 0, 1, 2: models 007, 027, 005; seed 3 has a lever and is bit-identical). The head stays shut, all states are finite, no solver warnings. The trajectories are no longer bit-identical: after 60 control steps with the same actions the base joints differ by up to about 1e-4 (seed 0) and by less than 1e-6 (seeds 1, 2). Add this task to `## generality` with your own run, and to the "Effect" list of `## pr_text`, which now reads as if `OpenStandMixerHead` were the only task that changes. | answered
3. Two statements to correct in `fix.md`: (a) the cost table marks the scene as "pin on", but seed 0 is StandMixer009, a lever, with the same state hash on both sides: 3 of the 4 pairs have the pin; the same holds for seed 3 of `OpenStandMixerHead` (StandMixer020, a lever); (b) `evidence/set_pos.json` was made before `update_state` was added to `set_head_pos`; with the final commit both rows open the head (`runs/review/set_pos.json`). Say which version made the row "without_sync". | answered

## remarks
- Only the closed position is locked. Real mixers of this kind also lock the raised head; the PR text says so. It is a possible later change.
- `NavigateKitchen`: the PR text gives the differences of its own five push-button seeds (base up to 3e-4, arm up to 0.011 rad, four of the five below 5e-6) and is right about them. On four further seeds, three with a push button differ by more than 5e-6 (seeds 6, 8, 9: base up to 5.1e-4, arm up to 0.015 rad), so such small differences are less typical than the text may suggest. They start at rounding level (below 1e-17) and grow; the head stays shut in all.
- `evidence/set_pos.json` reproduces except for one value near zero, which differs by 2e-19. `set_pos.py` does not neutralise RoboCasa's random counter order (`SCENE.md (not included)`, Determinism), which may be why; nothing depends on it.
- The fix makes the push-button episodes of `OpenStandMixerHead` unsolvable by the published demonstrations. The PR text says so plainly; upstream may decline for that reason.
- 11 dishwashers have a `button_lock_joint` that RoboCasa's code does not use: possibly the same kind of bug, a candidate for a later round, not part of this fix.
- When the pin comes on just inside the 1 % window it pulls the head shut over the last 0.8 deg in about 10 ms (up to 1.8 rad/s), much like a latch that clicks in (`runs/review/engage.json`).
- The commit has a placeholder author and carries a `Co-Authored-By` tool credit line: set or remove both before pushing.
- The stand-in was checked on seeds the Corrector had not used for it: 13 of 13 pairs give equal state hashes (and seed 26, which they had used); the compiled models of pretrain seed 88 differ only in file paths and random counter colours.
- The upstream suite says little here: 1 test passes on both versions, and the others fail or cannot be imported on both.

## checks_run
```bash
# First review. R = pjl/fixes/open_mixer-F01/runs/review, F = pjl/fixes/open_mixer-F01, C = pjl/cases/open_mixer-R01
python3 sim/tools/run.py --upstream   # neither repository has moved
git -C pjl/fixes/runs/robocasa merge-base pjl/open_mixer-F01 8471065f52d0; git diff 8471065f52d0 pjl/open_mixer-F01   # base is the pinned commit; the diff equals send.diff and the patch in fix.md
grep -rl "<equality" downloads/robocasa-assets   # none: the merge in kitchen.py adds only the pins
bash $R/q1.sh   # jobs1.txt: seed 26 (as is, stand-in, --base current.diff, real fix), target 50-55 and pretrain 84-90 (real fix, stand-in): 14 of 14 pairs equal; current.diff equals fix.diff
$PY $C/evidence/measure.py $R/measure.json $R/asis26 $R/real26   # head at most 90.65 deg as is, 0.035 deg fixed; pin up to 43.7 N m
$PY $F/scripts/compare_models.py $R/real_p88 $R/sd_p88   # 488 compared; only file paths and geom_rgba differ
$PY $R/nav_run.py ... (in q1.sh)   # NavigateKitchen, seeds 0-3: pin on in 3, lever in 1 (bit-identical); head shut, finite, no warnings
bash $F/scripts/bare_all.sh $R/bare ... (in q1.sh)   # table identical to evidence/bare_lock.md
$PY $F/scripts/transitions.py ... 7 20 and 6 5 (in q1.sh)   # both files identical to the Corrector's
$PY $F/scripts/set_pos.py $R/set_pos.json   # both rows open the head with the final commit (point 3b)
$PY $R/engage.py $R/engage.json $F/scripts   # pin switched on at 0.9 % of the range: shut at up to 1.75 rad/s, 42 to 154 N m peak
python3 pjl/suite.py --repo pjl/fixes/runs/robocasa --rev pjl/open_mixer-F01 --against 8471065f52d0 --py $PY --split file --jobs 2 --idle-min 3 --sample 30   # 1 passed, 5 failed, 2 errors on both; no test changed; sample of 6: none disagrees
black --check kitchen.py stand_mixer.py   # 22.10.0: unchanged
git merge-tree --write-tree fixbr pr<n>   # all 20 open PRs: 5 touch kitchen.py, none stand_mixer.py; 226, 208, 207, 206 clean; 212 conflicts only in README.md, setup.py, eval_utils.py
diff of explanation.before.html and explanation.html   # exactly the three minor corrections
ffmpeg frames of evidence/key.mp4   # as is opens, fixed stays shut
bash $R/cost.sh   # alone on the machine: pass, +1.9 % (-6.4 to +3.6 %), 94 runs, nothing open
$PY $F/scripts/env_run.py --side with ... --seed 3 --steps 2 --env OpenStandMixerHead   # StandMixer020, no pin
# Final ruling
python3 sim/tools/run.py --upstream   # neither repository has moved
git -C pjl/fixes/runs/robocasa diff 8471065f52d0 pjl/open_mixer-F01 | cmp - $F/send.diff   # same; branch still at a52a93d; fix.diff equals current.diff
diff $F/runs/ret/fix.before.md $F/fix.md   # only the text for the three points changed
grep -rniE "stand_?mixer" pjl/fixes/runs/robocasa/robocasa --include=*.py   # six tasks load a mixer, as fix.md says
bash $R/final/q.sh   # runs the next three
bash $F/scripts/navigate.sh $R/final/nav <without> <stand-in> <fix> 0 1 2 3 4 5 6 7 8 9   # seeds 0-5 give the Corrector's table; 6, 8, 9 pin on, 7 a lever and bit-identical; stand-in = real fix in 10 of 10; head shut, finite, no warnings
$PY $F/scripts/set_pos.py ... on 54aa82d and a52a93d   # 54aa82d: back at 0.07 % without the sync, 100 % with it; a52a93d: 100 % both ways
$RUN --seed 26 with the real fix, and with --base current.diff   # both 48a763e21064..., as in the first review
git -C pjl/fixes/runs/robocasa diff 54aa82d a52a93d   # one line: the update_state call in set_head_pos
```
