# Improvement proposal: physicist-judge-loop 0.5.0, run 2026-12-26-nevobiton8-r1-robosuite

Collected by pjl/improve.py at the end of a run. General rules and defects only; no simulation data.

## Lessons (pjl/lessons.md, generalised)
- Look first at actuators the simulator treats as ideal (no delay after the command, speed set only by force limit and damping) where success depends on timing between two motions: compare start delay and speed separately with the maker's limits and with logged command and state data from the same hardware model, and probe each part alone, because parts that look minor singly can decide results together (Q1, Q3, Q8) (scout, after accept)
- When a delay is put in front of a command path that already ramps or integrates the command, the two add up: measure every transition (closing, opening from a held object, first command after a reset, other control rates) against the real one, not only the transition the bug was found in (corrector, after approve)
- Before a fix is settled, check whether another fix or open pull request already carries one of its parts; send a part that does not affect the result separately, measure again without it, and run each pull request's own tests with both applied: patches that merge cleanly can still break each other's tests (corrector, after approve)

## Framework feedback from the roles
- `suite.py` runs the suite in one process, which exceeds small memory limits, and reports the out-of-memory kill as `hung`; it needs a built-in way to split into groups and to name the kill signal. With `--against`, naming a new test makes the whole group fail, because the test does not exist on the old version. `PJL_CAP_MODE=none` leaves test runs without any memory cap. (corrector)
- `git apply --index` right after a checkout or reset can fail with "does not match index" on this file system (`git update-index --refresh` cures it), and a build script that stops there leaves the old `fix.diff` in place; `suite.py` aborts a whole test group when it contains a test that does not exist on the `--against` side; running pytest with `python -m` from inside a clone silently tests that clone instead of the export on `PYTHONPATH`; the corrector instructions could ask for the test suites of parallel fixes to be run on the merged tree, not only for a clean apply. (corrector)
- `flip.py` applies one seed list to every scene, but the variants' middle thirds differ, so the "one" flip test takes several calls with no pooled verdict; the rules don't say how to report a `demo.diff` that changes after the test when a part is dropped; there is no shared helper for reading remote datasets or parquet files, though logged real-robot data was the decisive source; `reader.py` runs even when the page hasn't changed since its last report, which wasted one of the three allowed runs; and 60 minutes is tight when the real-world value has to be measured from raw data. (investigator)
- `reader.py` renders and then runs the agent in one blocking call of over two minutes, and the single reader run allowed on a return means the fixes it prompts are never re-read. `formats.md` does not say how to mark a kept part that is real but does not affect the result. `flip.py --push` reports only counts, so checking that two diffs flip the same seeds meant reading every `run.json`. (investigator)
- judge.md does not say whether a small rule failure on the page must trigger the one return ("justifies" in one sentence, "if anything fails … write review.md" in the next); "each kept part must matter" is not defined (matter for the result, or only for realism); flip.py --push gives only counts, so two corrections cannot be compared seed by seed from its output. (judge)
- `flip.py` silently reuses other roles' cached runs unless given `--fresh`, and its result doesn't say so, so a Judge can mistake cached results for an independent re-run; `judge.md` should require `--fresh` for re-runs, or the tool should print how many runs came from the cache. (judge)
- The post-verdict job is one line, but `judge.md` sends every launch through the full README first, most of which this step does not need; a short reading list for it (verdict, ruling, case, lessons, the lesson format) would save time. The lesson format could also give a length limit and say that the rule text must not contain the `|` separator. (judge)
- `suite.py --sample` assumes the whole suite was kept as one result, so it can't sample a suite that had to be run in groups, and I wrote my own sampler; a built-in grouped or per-test mode would help. The scene run command also prints about ten lines of simulator warnings per run, which buries its JSON result line. (reviewer)
- the core tools have no simple way to queue your own heavy scripts one at a time (a file lock inside the workspace did not hold here, so jobs overlapped and were killed for memory); `suite.py --against` gives up on a whole group if one test exists only on the new version; `suite.py --sample` does not fit suites that must be run in groups; `reviewer.md` does not cover a return written by the orchestrator after a HOLD. (reviewer)
- `flip.py --push` goes seed by seed across all pushes, so a broad sweep shows little until late; dropping pushes that stay inert after a few seeds would save most of the time. Several queued jobs competing for the single slot also starve short jobs such as a video render. `--fix` has no natural harmless control when the corrected parameter is zero today, such as a missing delay, and the instructions don't cover that. There is no PDF text tool, so datasheets could only be read second-hand. `scout.md` doesn't say how to rank a candidate that flips results only above an uncertain real value. (scout)
- (1) The scene check does not say how large a probe may be, or whether more probes may be tried after the first three flip nothing; a rule on this, and on reporting every probe tried, would stop a robust scene passing on one extreme value. (2) `flip.py` accepts several `--push` diffs but only one `--fix`, so each probe needs its own call. (3) The robosuite example recompiles numba for every new export; copying the pinned export's cache when a diff touches no Python avoids that. (4) The example's log description lacks array shapes and units, and its cameras and key bodies are hard-coded to one scene. (5) The full simulator clone took several minutes; the instructions could suggest starting it in the background first. (uplift)

## Blocked steps
none

## Suggestions from the user
none

## Proposed changes
Drafted by the orchestrator (an agent) from the notes above, and compared with the text of framework 0.5.0 and with the open proposals. Nothing here is implemented yet.

### Do first
1. **Give a hold that asks for a change its own path** (`README.md` step 6, `corrector.md`, `reviewer.md`).
   - What happened: the human held an approved fix because one part belonged in another pull request. The rules only say that nothing is sent. The Corrector and the Reviewer both stop once the review says `approve`, so the orchestrator archived the approval and wrote a review with outcome `return` in the human's name. That used up the single return, so any mistake in the revision would have ended in `reject`.
   - Change: `HOLD <fix-id>: change <what>` starts a revision. The orchestrator writes it to a file of its own (for example `hold.md`), the Corrector answers it, and the Reviewer reviews the result afresh. It does not count as the Reviewer's return.
2. **Run the tests of parallel fixes on the merged code** (`corrector.md`, `reviewer.md` F4).
   - What happened: two fixes to the same part merged cleanly in either order, and both measurements held. The new test of one still failed with both applied, because it assumed the old strength of the part that the other one changed.
   - Change: for every open fix that touches the same files, apply both, run the new tests of both, and name in `## pr_text` what the one merged second must change. An earlier proposal asks for the merge check alone; this adds the tests.
3. **Measure every transition when a delay or a ramp is added** (`corrector.md`, the check of side effects).
   - What happened: a delay in front of a command that was already ramped fixed one direction and would have made the opposite one too late.
   - Change: list the transitions of the changed command path (both directions, from a loaded state, the first command after a reset, other control rates) and compare each with its real value.
4. **Say in the output when runs came from the cache** (`flip.py`, `judge.md`).
   - What happened: without `--fresh`, `flip.py` reuses runs that another role finished, and its result does not say so. A Judge can take them for an independent repeat.
   - Change: print the number of reused runs in `flips.md` and on the result line. `judge.md` and `reviewer.md` ask for `--fresh` when a repeat is meant as a check.

### Small fixes
- `suite.py`: with `--against`, leave out a test that does not exist on the old version and list it as new, instead of failing the whole group. Splitting a suite and naming a kill for memory are in an earlier proposal; this run needed both again.
- `suite.py --sample`: draw from several kept group results, not only from one whole suite.
- `flip.py --push`: write the seeds that changed, per push, to `pushes.md`, so that two corrections can be compared seed by seed.
- `export.py`: the title of a finding comes from the Scout's candidate and keeps its first estimate. Take it from the case when the case states one; here a wrong factor had to be corrected by hand.
- `corrector.md`: a build script that stops at `git apply --index` leaves the old `fix.diff` in place. Run `git update-index --refresh` first, and stop loudly on failure.
- `README.md`, Requirements: name a PDF text tool, because makers' data sheets are often the source.

### Discuss
- How large a probe of the scene check may be, and whether more probes may be tried after the first three change nothing.
- What "each kept part must matter" means for a part that is real but does not change the result: keep it, or send it separately.
- How to rank a candidate that changes results only above an uncertain real value.
