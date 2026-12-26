# Improvement proposal: physicist-judge-loop 0.4.0, run 2026-12-25-morenoraf-r1

Collected by pjl/improve.py at the end of a run. General rules and defects only; no simulation data.

## Lessons (pjl/lessons.md, generalised)
- A parameter left at an engine or class default is an accepted wrong-parameter finding even when the simulator names no material, if the model's own cues (textures, density) imply one, the logged state needs a value above every sourced value for it, and the result still flips against a harmless change with the correction set at the highest sourced values, not only at the preferred one; state the remaining material doubt openly (Q5, Q7, Q8) (investigator, after accept)
- Put a missing material value on the parts whose own definition states the material, not on the shared class default; list every other object with the same cue, and give a tested or openly untested reason for each one left alone (corrector, after approve)

## Framework feedback from the roles
- `cost.py` spends most of its time on extra pairs for noisy environments even when both sides do bit-identical work, and it could skip those; `suite.py` runs two versions one after the other and its kept result depends on `--jobs`, which the Reviewer has to know; the Corrector instructions could warn that a case's own measurement script may build parts with class defaults and so miss a fix placed elsewhere, and that generality runs may need a fixed `PYTHONHASHSEED`. (corrector)
- render.py` and `reader.py` need a Chromium that the setup neither installs nor records, so each launch has to find `PJL_CHROME` again; `flip.py` runs one job at a time unless `PJL_SLOTS` is set, and repeats the as-is and control runs for every extra correction value; there is no guidance or tool for resuming an interrupted launch, such as a one-command check of existing evidence against fresh hashes; the reader sees only still screenshots, so it always reports video captions as unclear. (investigator)
- judge.md does not say what to do when the Judge's own flip test comes back `unclear` (whether to extend, how far, how to report both results), and its default seed count is too small when many unused seeds already succeed as is; `flip.py` takes one seed list for all scenes, so variants with different seed ranges cannot be extended or pooled in one run; running the reproduce commands one after another is slow, and a ready-made parallel re-run script with redirected outputs would help. (judge)
- `judge.md` tells every launch to read all of the README first, though a launch that only records the verdict needs just the verdict, case, ruling and lesson format, so a short reading list for that mode would save time; the lesson line's role field also doesn't say whether it means the role that writes the lesson or the role it is for. (judge)
- `cost.py` can leave an environment "open" after 40 pairs even when the fix provably does not reach it (identical model and trajectories), so a bit-identity shortcut would save most of the timing time; `reviewer.md` asks for "any it left open" without saying whether one or all must be re-timed; the rule of one heavy job at a time conflicts with the scene notes that allow several slots for untimed runs. (reviewer)
- The scout instructions don't say to check the simulator's open pull requests for fixes already proposed, or how to rank such candidates. The merge rule is ambiguous when interacting defects are already split into separate upstream fixes. "Leave the last half of the seeds unused" doesn't say which seed set it means, or whether an `unclear` test may be extended. `flip.py` runs one correction per call and re-runs the as-is side in every output folder, so sharing those runs would save time. No PDF text tool is listed in the requirements, although datasheets and papers are often PDFs. (scout)
- The scene check comes only after the full checks, but it can force a scene redesign, so it should run before the determinism passes; advice to spread difficulty across seeds, so that few sit near the threshold, would have saved one iteration. "One at a time" in uplift.md conflicts with the `PJL_SLOTS` setting in the README. The example tools needed fixes: exports went to `/tmp`, outside the workspace; `matplotlib` was an undeclared dependency; the logs lacked shapes and units; and there was no helper for running many seeds or writing the baseline. The rule for logged seeds does not say what to do when the first seed is also the lowest or highest. (uplift)

## Blocked steps
none

## Suggestions from the user
- Physics unit tests: before the Scout reads code, run a small set of simple tests with a known answer on the scene's own parts (for example: tilt a part until it slides, drop it, push it, spin it) and compare with the formula or a published value. Each mismatch is a candidate with a number attached.
- Cross-simulator testing: run the same small scene in a second simulator and look at where the two disagree. A disagreement does not say which one is wrong, so use it to find candidates, never as evidence on its own.
- Real-world data: compare scene parameters and motions with public robot datasets (for example DROID) as a third, independent source of candidates.

## Proposed changes
Drafted by the orchestrator (an agent) from the notes above, and compared with the text of framework 0.5.0. Nothing here is implemented yet.

### Do first
1. **Give the Scout tests with a known answer** (`scout.md`, `uplift.md`; from the user's first suggestion).
   - Change: the Uplift adds a few short tests on the scene's own parts (tilt until it slides, drop, push, spin), and the Scout compares each result with the formula or a published value before it reads code. A mismatch is a lead for a candidate; it still needs the flip test.
2. **Search the simulator's open pull requests** (`scout.md`).
   - What happened: two of the top three candidates already had an open upstream pull request from someone else.
   - Change: 0.5.0 compares suspicions with the findings recorded in this repository. Also search the simulator's own open pull requests, and park a candidate that one of them already corrects.
3. **Report the unused-seed result in the pull request text** (`corrector.md`, `reviewer.md` F4).
   - What happened: the text gave only the seeds the case was built on, where the effect was largest. The orchestrator added the smaller unused-seed result before sending. The proposal of run 2026-12-25-shaal-r1 reports the same gap.
4. **Skip timing where the fix provably changes nothing** (`cost.py`, `reviewer.md` F2). Two roles asked for this.
   - What happened: environments with identical models and trajectories on both sides still used all 40 pairs and stayed "open" because of timing noise.
   - Change: when both sides give the same model and the same state hash, report the environment as "not reached by the fix" and do not time it further.

### Small fixes
- `corrector.md`: a case's own measurement script may build parts with class defaults and so miss a fix placed elsewhere; measure on the environment's own parts. Generality runs may need a fixed `PYTHONHASHSEED`.
- `README.md`, Requirements: on a bare Linux or WSL system, a downloaded Chromium also needs system libraries (for example `libnss3` and `libnspr4`).
- `improve.py`: a feedback line that starts with a backtick loses it. Repaired by hand above.

### Discuss
- A documented way to resume after a role is interrupted: which existing evidence may be kept, and how to check it against fresh runs.
- Cross-simulator tests and public robot data as further sources of candidates (the user's second and third suggestions): how to match scenes and parameters well enough that a difference means something.
