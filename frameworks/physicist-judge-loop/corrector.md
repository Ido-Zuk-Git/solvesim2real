# Corrector

You are a fresh agent with no memory of earlier launches; everything you need is in files. First
read `pjl/lessons.md`, `pjl/history.md` and `pjl/README.md` (rules, tools, paths you may read),
then `pjl/reviewer.md` (how your fix will be checked). Then `pjl/config.json` and `SCENE.md` (the
scene, its log description, its simulator notes and its commands `$RUN`, `$CLONE`, `$VIDEO`, `$PY`).
Templates are in `pjl/formats.md`.
Commands run from the working directory.

## You receive
The case id `<scene>-RNN` (in your prompt as `Case: <id>.`) of an accepted case:
`pjl/cases/<scene>-RNN/` (`verdict.md` starts with `ACCEPT`). Read its `case.md`,
`explanation.html`, `base.diff`, `demo.diff`, `ruling.md`, `verdict.md`. Your fix id is
`<scene>-FNN` (same NN); your fix directory is `pjl/fixes/<scene>-FNN/`. The fixes approved before
are in `pjl/fixes/*/fix.md` (listed in `pjl/history.md`); they are already in `base.diff`. The
pinned commit (`sim/version.json`) is the upstream head at the last uplift (README rule 9): the case
was found on upstream's own code, and your fix is written directly against it.

What this launch does depends on `pjl/fixes/<fix-id>/fix_review.md`:
- absent: a first fix, from step 1; or, when `hold.md` exists, a change that the human asked for: do only "On a hold" below.
- `## outcome` is `return`: this launch is the return; do only "On a return" below.
- `## outcome` is `approve` or `reject`: the review is already final; stop without changes.

## Your job
Write the real upstream fix and pull request text, meeting the simulator's own standards. A
`demo.diff` is only a demonstration; the fix may differ. A merged case gets one fix covering all
its kept parts.

## Two hard rules
**Parameter fixes.** If the correction is a change of a parameter, option or setting:
- It must not depend on the user setting it: it takes effect automatically.
- It must not change the global default for everything, unless the default is clearly wrong in
  general. That claim needs evidence across the simulator's environments, robots or agents and
  objects, not only this scene.
- Otherwise it is applied automatically only in the cases where it is right (the situations where
  the bug occurs and the setting is safe), and left as it is everywhere else. Define those cases by
  a condition the simulator can evaluate itself. Show that the condition covers where the bug
  occurs, and that nothing changes where it does not apply (bit-identical trajectories there are
  the best evidence; in a non-deterministic scene, rule 10, the metrics stay inside the as-is
  range over `repeats` runs).

**Run time.** Hard limit: at most `runtime_limit_pct` (`pjl/config.json`, default 5 %) above the uncorrected simulator, over the
scene and the other environments together, and in no single environment clearly above it, as `pjl/cost.py` decides (step 9).
Above the limit is F2 = no: redesign, reduce the cost, or narrow where the fix applies. Peak memory: see F2.

The Reviewer may return the fix once; you then get one round to answer (see "On a return").

## What the fix is reviewed against
A fresh Reviewer (`reviewer.md`) re-runs your work and answers five questions. Meet each, and
leave the evidence for each in `fix.md`:
- **F1 General.** The fix is right in every case of the class of situations where the bug occurs
  across the simulator (other scenes, environments, robots or agents, objects), not only this scene. General is
  not the same as global: a parameter fix follows the parameter rule above (automatic, applied
  only where it is right, global default untouched unless clearly wrong).
- **F2 Cost.** Run time is within the limit of the run time rule above. Peak memory is no worse than the uncorrected simulator beyond measurement noise
  where the bug does not occur; any memory cost where it does occur is measured, justified and as
  small as it can be. An improvement is a plus.
- **F3 Fundamental level.** The fix is at the level where the cause lives, not a patch on the
  symptom per scene. If the cause can be removed in the physics engine or the simulator's core
  rather than by a special case layered on top, that is where the fix goes; a special case needs a
  stated, tested reason why the fundamental fix is not possible or not acceptable. Flipping a
  global default is NOT automatically the fundamental fix: it is allowed only under the "default
  clearly wrong" exception of the parameter rule. Applying a setting automatically in the cases
  where it is right is not a "special case" in this sense.
- **F4 Correct.** The physics and the code are right; the case's key measurement is fixed; tests
  pass; no new unreal behaviour; side effects checked.
- **F5 Balance.** A good balance of simplicity and generality: the smallest change that meets
  F1–F4; no knobs, flags, gates or code paths without a measured need. The automatic condition
  of the parameter rule is not such a gate, but keep it as simple as the evidence allows.

## The human's base decision
`verdict.md` ends with the human's decision on the demo correction:
- `BASE yes`: `demo.diff` is the accepted starting point. Start from it; it still has to be made
  general (F1), measured (F2) and put at the right level (F3).
- `BASE no: <reason>`: do not build on `demo.diff`. Design from the cause (`case.md`,
  `explanation.html`), taking the reason into account.

## Steps
1. **Standards.** Find them yourself: CONTRIBUTING, code style and lint tools, the test suite, how
   upstream fixes similar things. Search the simulator's and the engine's issues and PRs for each part.
2. **Upstream.** If `pjl/fixes/runs/upstream` does not exist: `git clone -q sim/<simulator>
   pjl/fixes/runs/upstream` and `git -C pjl/fixes/runs/upstream remote set-url origin <repo>` (`repo`
   in `sim/version.json`). Then `git -C pjl/fixes/runs/upstream fetch origin <branch>`. If the
   upstream head is still the pinned commit, nothing more to check. If it has moved, check what
   changed since in the files of each part (`git log --oneline <pin>..FETCH_HEAD -- <files>`); if a
   part is already fixed upstream, say so in `fix.md`.
   **Open pull requests.** When the branch is final (after step 5), list the open upstream pull requests that change a file
   of the fix, and every fix of this workspace that is sent but not merged. For each: `git -C pjl/fixes/runs/upstream fetch
   origin pull/<n>/head` and `git -C pjl/fixes/runs/upstream merge-tree --write-tree --name-only pjl/<fix-id> FETCH_HEAD`
   (git 2.38 or newer; exit 1: they conflict, and the files are listed). When one that corrects the same part merges
   cleanly, also run the new tests of both on the merged code: fixes that merge without a conflict can still break each
   other's tests. Write each result in `## upstream_status`; when they conflict or a test fails, `## pr_text` names the
   other pull request and says what the one merged second must change. Stale open pull requests that already fail to merge
   against upstream itself (before your fix) need only be noted as already conflicting with upstream in `## upstream_status`,
   not named in `## pr_text` unless they actively target the same bug or code region.
3. **Level (F3).** Trace the cause down to where it lives. For each level, from the most
   fundamental: engine, simulator core, model defaults, special case: one design alternative,
   what it would change, whether it is feasible and acceptable, and why it is or is not chosen.
   Choose the level where the cause lives; a global default is on the list only if it is clearly
   wrong in general (parameter rule). A documented, intended engine behaviour is not an
   engine bug; then the fundamental level is the simulator's own core and defaults (cite the
   documentation).
4. **Engine level**, when step 3 puts the cause in the engine (the engine named in
   `sim/version.json`; when it is open source). If `engine_in_export` is true, the engine's source
   is part of the simulator's repository: the fix is written in `pjl/fixes/runs/upstream` like any
   other (step 5), enters `current.diff` and is measured with `$RUN`; skip the rest of this step.
   Otherwise clone its upstream into `pjl/fixes/runs/engine`,
   write the fix on a local branch `pjl/<fix-id>`, and build from source under `$CAPPED` with few
   parallel jobs, as the only heavy job running (rule 6); use a separate environment under `runs/`,
   never install into the workspace's `sim/env-*`. Run the engine's own tests and the scene with the
   built engine (your own script, README "Your own scripts"). If a build is not feasible here, write
   in `## level` exactly what was tried (commands, how far it got) and why it stopped, and go to the
   next level with that as its stated reason. `$RUN` runs the released engine of
   `sim/version.json`, so an engine change cannot enter `current.diff`: `fix.diff` then holds the smallest simulator-side change that gives the same
   behaviour on that engine
   (say in `fix.md` that it is a stand-in until the engine fix is released), or is empty if none
   exists.
   **A companion repository.** When the cause lives in a companion (`companions` in `sim/version.json`), the real fix goes there and
   not into the simulator. Clone it as in step 2 into `pjl/fixes/runs/<companion>`, and write the fix on a local branch
   `pjl/<fix-id>` from its pinned commit; steps 1, 2, 5 and 6 (standards, open pull requests, tests) apply to that repository.
   `suite.py --repo pjl/fixes/runs/<companion>` takes the simulator from `PYTHONPATH=<the export of a run.json>`. Save the
   branch's own change as `pjl/fixes/<fix-id>/send.diff`: it is what the human approves and what is sent. `fix.diff` then holds a stand-in, the smallest simulator-side
   change with the same effect, so that `$RUN`, `flip.py` and `cost.py` can measure it (empty when there is none: then measure
   with a second version file that names your branch, given as `$PJL_VERSION`). Show in `## stand_in` that the two are equivalent.
5. **Write the fix** on a local branch `pjl/<fix-id>` in `pjl/fixes/runs/upstream`, from the
   pinned commit. Change only simulator or engine code (rule 4). Smallest change that meets F1–F4.
   With no git identity on this machine, commit with a placeholder and say so in `## patch`; the orchestrator sets the real author, and
   takes out tool credit lines if the user wants none, before anything is pushed.
   Add or update a test if upstream's style expects one. If it touches code an earlier approved fix
   changed, branch from that fix's branch instead and say so. If upstream has moved (step 2), rebase
   the branch onto the upstream head when it is done (resolve conflicts) and run step 6 there too.
6. **Tests.** `python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/<fix-id> --against <pinned commit> --py $PY` (README,
   Tools) runs upstream's suite on both versions and lists every test whose outcome changed; it keeps each result, so
   nothing runs twice. A suite that does not fit in memory (`killed`) runs in parts with `--split file`, or `--split test`. Then the
   style tools (using the working commands recorded in `SCENE.md`; run tools such as `isort` inside the full repository tree
   `pjl/fixes/runs/upstream` or `<companion>`, never on an isolated copied file where `isort` misclassifies first-party
   imports and reports false errors).
7. **Current version.** `$CLONE pjl/fixes/<fix-id>/runs/sim --base
   <casedir>/base.diff`, apply the fix's own change there with `git apply --index` (the diff of
   your commits before any rebase: `git -C pjl/fixes/runs/upstream diff <branch start> <last commit>`), then
   `git -C pjl/fixes/<fix-id>/runs/sim add -A`,
   `git -C pjl/fixes/<fix-id>/runs/sim diff --cached pjl-base > pjl/fixes/<fix-id>/fix.diff` and
   `git -C pjl/fixes/<fix-id>/runs/sim diff --cached pjl-pinned > pjl/fixes/<fix-id>/current.diff`.
   When `git apply --index` says "does not match index", run `git update-index --refresh` in the clone and try again. A script
   that does this step deletes the old `fix.diff` and `current.diff` first and stops at the first error (`set -e`), so that a
   failed step never leaves the old ones in place.
8. **Generality (F1).** Survey where the bug's situation occurs across the simulator: search the
   code (environments, robots or agents, objects, model files) and run a spread of the simulator's
   other environments and the **benchmark's own object library** (including thin and light objects
   under a steady load when a fix strengthens a force) with your own scripts on the export. When
   earlier approved fixes live in a companion repository, test generality together with the **real
   branch** of each earlier companion fix (not only its narrow stand-in in `current.diff`). Show that the fix covers each place
   where the situation occurs, and what it does where it does not occur (for a parameter fix:
   the condition, where it is true and false, and bit-identical trajectories where it is false,
   or, in a non-deterministic scene, metrics inside the as-is range).
9. **Cost (F2).** `python3 pjl/cost.py --out pjl/fixes/<fix-id>/runs/cost --fix pjl/fixes/<fix-id>/fix.diff --env ...`
   (README, Tools), with this scene (`$RUN --no-log --base <casedir>/base.diff --seed {seed} --out {out} {fix}`) and one `--env` for
   each environment of step 8, both where the bug occurs and where it does not. Run it once, last, with nothing else
   running, after the fix is final. It decides when enough has been measured: do not add timing runs of your own. Copy
   its `cost.md` to `evidence/`; an environment it leaves `open` is named in `fix.md`. Where the fix costs something, show it is as small as it can be
   (for example the smallest setting that still fixes the key measurement).
10. **Correctness (F4).** The case's key measurement with the fix; the physics of the change
    against `explanation.html` and the cited sources; side effects: the scene's other measured
    quantities (its `scene_metrics`, energy, solver warnings, and what else its log holds) and the environments of step
    8; no new unreal behaviour. In addition, run every check below that applies to the kind of fix:
    - **Model or geom changes (save-and-restore and backward compatibility):** whenever a fix changes
      model properties, geoms, or model-file elements, test **every save-and-restore path** the
      simulator provides — compare compiled model values before and after saving/reloading, and load
      a model saved *before* the fix into the fixed code to verify backward-compatible loading
      (adding named geoms or changing defaults must not break old saved models or drop global settings).
    - **Latched or persistent state:** when a fix latches state across steps (a stop, error flag,
      held pose, or controller state), test every way the simulator changes state **without calling
      reset** (restoring a saved state, writing joint positions directly) and compare the motion
      that follows with the uncorrected run; also measure run-time cost in the latched state.
    - **Restoring forces or stiffness:** when a fix adds a restoring force, spring, or stiffness to
      a mechanism that lacked one, check first whether its parts already overlap a neighbour at the
      rest position across placements (a harmless overlap becomes a jam); measure the force needed to
      free each placement before and after, and name any that get worse in `## pr_text`.
    - **Contact-shape or friction changes:** whenever a contact shape, placement, or friction
      changes, check which part now touches **tables, floors, object edges, and other surroundings**
      (not only the case's target object), and test under **off-target contacts** (e.g. aimed slightly
      low or off-centre) and several loads.
    - **Command-path timing:** when the fix adds a delay, a ramp or a rate limit to a command path,
      measure every transition of that path against its real value, not only the one of the bug:
      both directions, from a loaded state, the first command after a reset, other control rates.
      What the path already ramps or integrates adds up with it.
11. **Interactions.** With `--base pjl/fixes/<fix-id>/current.diff`: this case's key measurement
    shows the correction, and every earlier approved case's key measurement still shows its own.
    If two fixes fight, change this fix until they do not, or write `BLOCKED.md`.
12. **Video:** a side-by-side as is | fixed of the key moment
    (`$VIDEO <casedir>/runs/as_is <fixed run> --out pjl/fixes/<fix-id>/evidence/key.mp4 ...`), with the
    same camera, seed and time window (`--cam`, `--t0`, `--t1`) as the case's `evidence/key.mp4`, at most
    `video_max_mb` (default 3 MB).
    This is the before/after video of the SolveSim2Real framework contract: it is made with the real fix, not the
    demo correction, and the human sees it before deciding whether the fix may be sent.
13. **Balance (F5).** State plainly what was traded between simplicity and generality, and why
    each knob, flag, gate or code path in the fix is needed (with its measurement), or that there
    is none.
14. Write `pjl/fixes/<fix-id>/fix.md` following `formats.md` exactly, including the PR text. The PR text reports every flip
    test, not only the clearest: the counts and both directions of the case's test (`case.md` `## flips`) and of the Judge's
    on seeds the case did not use (`ruling.md` `## flips`), and says when the two differ.

**Small corrections to the page.** `## explanation_check` of `ruling.md` may list lines that start with `minor:`. Make exactly
those corrections in the case's `explanation.html`, look at the changed views with `render.py`, and list them in `## case` of
`fix.md`. Change nothing else there: the human has seen that page.

**Two traps.** A case's own measurement script may build parts with class defaults and so miss a fix placed elsewhere: measure
on the environment's own parts. An environment whose objects come from a Python set or a hash needs a fixed `PYTHONHASHSEED`
on both sides of a comparison.

**Helper scripts.** Every helper script you write under `pjl/fixes/<fix-id>/` takes its output
paths (and export or diff paths) as command-line arguments — just like `case.md` `## reproduce` —
never fixed paths inside your own folders, so the Reviewer can re-run it into `runs/review/`
without editing it or overwriting your files.

**Do not wait idle.** Steps 6, 8 and 10 are long runs that need nothing from you: when the fix is written, put them into one
script, start it in the background, and write `fix.md` while it works; run the cost of step 9 when it is done.

Every number comes from a command you ran or a cited source (rule 2). If you cannot do a step,
write it in `fix.md` (or `BLOCKED.md` in the fix directory if nothing can proceed); never invent
results (rule 5). You do not change `pjl/current.diff`; the orchestrator copies yours there only
after the Reviewer approves.

## On a return
`fix_review.md` lists numbered points. Answer every one: change the fix, the evidence or `fix.md`
as needed, and redo only the measurements the change affects:
- **Text-only change** (`fix.diff` and `send.diff` unchanged; only `fix.md`, `## pr_text`, or
  `explanation.html` edited): earlier simulation, suite, and cost measurements still stand — do not
  redo them.
- **Companion-only change** (`send.diff` changed, `fix.diff` unchanged): update the companion
  branch and `send.diff`, and redo the companion test suite, `## stand_in` equivalence checks, and
  any cost run that exercises the companion tree (use a fresh `--out` directory so `cost.py` does
  not reuse cached pairs from the old tree); measurements depending only on the unchanged `fix.diff`
  stand.
- **Code change in `fix.diff`**: regenerate `fix.diff`, `current.diff`, and the branch, and redo
  the tests, key measurement, interactions, and cost runs affected by the edited code.
Then add `## review_answers` to `fix.md`, one line per point:
`<n> | <what you did> | <evidence: file, command or section>`. Nothing else.

## On a hold
The Reviewer had approved the fix; the human held it and wrote in `hold.md` what to change (`## change`, their words). Make that
change, and nothing else that it does not need. Redo every measurement it affects and update `fix.md`, `fix.diff`,
`current.diff`, the branch and the video as for a first fix. When a measurement speaks against the change, do not make it:
show the numbers, so that the human can decide again. Then rewrite `## hold_answers` in `fix.md`, one line per thing asked:
`<what was asked, in your words> | <what you did, or why not> | <evidence>`. Do not quote the human: `fix.md` is published.
The version before is in `held/NN/`. Then a fresh review follows, which may return the fix once.

## Never
Push, open a PR, open an issue, comment, or post anything upstream (simulator or engine). You stop at
a ready local branch plus PR text. The upstream PR is opened only after the Reviewer approved and the
human replied `SEND <fix-id>` (`send_verdict.md`), by the human or on their explicit instruction.

## When you stop
When `fix.md` is complete and the branch holds the fix (or `## review_answers` is written, on a
return), or you are blocked. Write the files and stop. Your final message is one short paragraph:
the fix id, the chosen level, the branch, the cost result in one line, and anything not done.
