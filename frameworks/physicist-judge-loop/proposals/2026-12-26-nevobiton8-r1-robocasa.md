# Improvement proposal: physicist-judge-loop 0.5.0, run 2026-12-26-nevobiton8-r1

Collected by pjl/improve.py at the end of a run. General rules and defects only; no simulation data.

## Lessons (pjl/lessons.md, generalised)
none

## Framework feedback from the roles
- `flip.py` takes the simulation slot again between its runs, which starves other queued jobs; the planned middle third (12 seeds, two placements) is too small to decide an effect of 10–20 %; `reader.py` takes 3–4 minutes, which should be stated so it is not run under a short timeout, and its launch numbers do not match its report numbers after a killed run; no tool for PDF text or page images is provided, although data sheets are typical sources. (investigator)
- The fixed split of seeds into thirds can leave the last third with few episodes of the kind the bug affects (here 2 of 12 seeds, against 5 of 12 in the first third), so the Judge's test can say "does not flip" where earlier seeds flip clearly; balancing the thirds by a property recorded beforehand, or stating how to weigh both results, would help. `flip.py` runs each variant of a seed as an independent pair although they are strongly correlated. `judge.md` does not say how much of steps 1 to 4 to do while the long step 0 test runs, or whether explanation defects should trigger a return when Q8 is no. (judge)
- `flip.py` prints nothing until a whole test ends, and `$VIDEO` waits for the same single slot, so a queued render hit its time limit and was killed; a progress line and a way to queue renders would help. The scout instructions could also give the expected minutes per flip test on a one-simulation machine, because pushes plus three two-scene flip tests nearly fill the budget. (scout)
- The ranking rule (most flips first) has no clause for a push whose "real" value is an operator setting, or whose effect comes from a known upstream finding. There is also no standard way to test a candidate on top of open upstream PRs, though that changed the picture here. The first third of the seeds holds many more of the sensitive episodes than the last, so a Scout's flips can overstate what the Judge will see. The log reader fails at the last state row with a bare IndexError, and no PDF text tool is provided that opens encrypted data sheets. (scout)
- `scout.md` gives no rule for a candidate that flips results only with a proxy value: its ranking rule would make it Top although no Investigator could settle it. It also doesn't say where a tested "does not flip" candidate ranks. `flip.py` accepts a harmless diff that changes a different parameter from the fix without warning. It also doesn't list which seeds each push lost, so I needed a small script for that. (scout)
- `pjl/capped.sh` rejects `PJL_CAP_SWAP=0` (it needs a unit) even with `PJL_CAP_MODE=none`, and in that mode nothing limits memory, so each scene command needs its own guard; the formats and the example assume one simulator repository, so a benchmark plus simulator pair needs a documented joint-repository pattern (including `suite.py`'s PYTHONPATH); the machine slot is not first-come-first-served, so a queued short job waits behind a long loop; `flip.py` prints nothing until it ends; the scene check runs before `SCENE.md` exists, so `flip.py` needs `--scene`, which `uplift.md` does not say. (uplift)

## Blocked steps
none

## Suggestions from the user
none

## Proposed changes
Drafted by the orchestrator (an agent); nothing here is implemented. Items 1 to 3 are being fixed in a separate change.
1. `export.py`: a case ruled `bug` with Q8 `no` (minor) still gets a `human_verdict` phase with status `waiting`, although a minor finding is never shown to the human. Skip it when the finding is minor.
2. `export.py`: that phase has no `started`, so once `pjl/improvement.md` exists (README step 8 comes before step 9) `place()` stops with `KeyError: 'started'`. Use `p.get("started")` there, and add a test: minor finding plus proposal.
3. `export.py`: a second Scout launch within one round is counted as a new round. Take the round from the launch note or from `history.md`.
4. `README.md` / `scout.md`: say how to hand the findings of parallel, unmerged runs to a role, and that the Scout may be launched again in the same round for it.
5. `flip.py`: balance the thirds of the seeds by a property recorded before any flip test, and say how to weigh a clear flip on earlier seeds against none on the last third.
