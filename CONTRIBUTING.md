# Contributing to SolveSim2Real

Thank you. There are three ways to contribute. All of them are pull requests to this repository.

To propose a benchmark for the registry, open an issue with the "Propose a benchmark" template
(how the launch set was chosen: [registry/SOURCES.md](registry/SOURCES.md)).

## 1. Correct a simulation
1. Pick an open simulation on [solvesim2real.com](https://solvesim2real.com) (or in
   `registry/benchmarks/`). `python3 tools/open_cases.py` lists the benchmarks by
   [priority label](registry/README.md#priority-which-benchmark-to-suggest-first): prefer an `active` one, where a correction
   is likely to be merged. With a benchmark id it lists the open cases; check the
   open issues and pull requests too, so two people do not work on the same case; open an issue ("Claim a simulation") to say you are on it.
   Keep its title `Claim: <benchmark> / <case>`: the website then shows the case as started, claimed
   by you, until your progress record is merged; closing the issue without a record takes the claim
   off the site.
   **Claims** expire after **7 days** without a comment on the issue or an open pull request of yours for the case;
   a comment that says you are still on it is enough to keep one. You can hold 5 open claims at a time. A claim that
   expired, or a sixth one, is closed with a comment (`tools/claims.py`, every day and when a claim is opened).
   A case whose record has an **active** run is taken. A case whose runs all ended (finished,
   rejected, or ruled not a bug) may get a new run: add yours to the same record; earlier runs are
   kept.
2. Choose a framework ([frameworks/](frameworks/README.md)) and create a workspace pointed at the
   simulation:
   ```
   python3 tools/init_workspace.py ../my-workspace --framework physicist-judge-loop \
       --benchmark <benchmark id> --case <case id>
   ```
   The framework asks which coding agent and model to use for each of its agent slots. Frameworks
   are simulator-agnostic: the Physicist–Judge Loop's first role sets the simulation up from this
   pointer. It has so far been run on one simulation only (robosuite Lift, MuJoCo); runs on the
   other simulators are exactly what is wanted. Some benchmarks need a GPU or gated assets (see
   the benchmark's notes in the registry).
3. Run the framework. Every finding comes with an explanation file and before/after videos, and
   you (or another human; no name needed) verify the finding and then its correction (the
   [framework contract](frameworks/README.md#the-framework-contract)).
4. **Only after you verified the correction, open the upstream pull request to the simulator
   yourself**, from your own account (or let the agent open it, on your explicit instruction). No
   agent opens it on its own. Your GitHub handle is the credit.
5. At the end of the run the framework asks you what should change in it and writes an improvement
   proposal, the text of an issue here; read it, and open the issue if you want to (path 2).
6. Export the run and open a pull request here. For the Physicist–Judge Loop:
   ```
   cd ../my-workspace
   python3 pjl/export.py --repo ../solvesim2real --benchmark <benchmark id> --case <case id> \
       --contributor <your GitHub user> [--verifier <GitHub user of the verifier, optional>] \
       --pr <fix id>=https://github.com/<owner>/<repo>/pull/<n>
   cd ../solvesim2real && python3 tools/validate.py
   ```
   You may also submit a run that has not reached a fix yet (candidates, a withdrawn or rejected
   case): that is progress too. If you stop such a run for good, export it with `--ended` (and say why
   with `--note`): it is then recorded as finished, and the case is open to others.

### What a simulation-correction pull request must contain
Results come in a pull request of their own: **one run**, that is its results folder and its case's progress
record, **and no other file**. A tool or framework change, or a second run, goes in another pull request, and
an improvement proposal in an issue (CI: `tools/check_ownership.py`).
- One progress record, `registry/progress/<benchmark>/<case slug>.json`, valid against
  [`registry/schema/progress.schema.json`](registry/schema/progress.schema.json), with your run
  added (earlier runs kept), every agent slot of the framework recorded or marked not run yet, and
  the pinned simulator version.
- Its results folder, `contributions/<benchmark>/<case slug>/<run id>/`, with the files the
  framework requires, within the limits in [contributions/README.md](contributions/README.md);
  heavier files are hosted elsewhere and linked in `LINKS.md`.
- For every finding a human verified: its explanation file (one self-contained HTML file, no
  scripts, no external requests) in the results folder.
- For an upstream PR: the human verification of the finding and of the correction (both yes,
  each dated; naming the verifier is optional) before the PR, the before/after videos made with the correction (MP4,
  H.264), the review's approval, the measured run-time cost (at most 5 %), the PR URL and your handle.
- Nothing personal or machine-specific: no home-directory paths, user names or tokens. The exporter
  removes known kinds of credentials and `tools/validate.py` refuses them; neither can see one in a
  picture or a video. A credential that was pushed is public, also after you remove it: revoke it.
- Of the upstream PR only the URL: its state, dates and author come from the tracker. The PR must be in
  the benchmark's own repository or its simulator's (for another one, such as the physics engine's,
  ask a maintainer to add it to `upstream_repos` in the benchmark's file).
- The correction in the results folder (`correction.diff`) is the one sent upstream. CI reads the upstream PR
  (`tools/check_upstream.py`): opened by you, after the human verified the correction, and changing the same
  lines of the same files. A difference in test files only is a warning. If you changed the upstream PR
  since, update the diff here and have the human verify what changed.
- Your run under your own GitHub handle, the one that opens the pull request.
- `python3 tools/validate.py` passes (CI runs it on every pull request).
- Other contributors' runs are left alone: a pull request may add a run, or change your own, but
  may not remove a run or change another contributor's run or its results folder. CI checks this
  (`tools/check_ownership.py`); a maintainer can allow an exception with the label
  `maintainer-override`.

### Automatic merging
A maintainer merges pull requests. For the contributors listed in [`.github/auto-merge.json`](.github/auto-merge.json),
a pull request that only adds a run is merged by `.github/workflows/auto-merge.yml` once its checks pass; the rules
are at the top of [`tools/auto_merge.py`](tools/auto_merge.py). In short: one new run of your own, from your own
fork, on a case where nobody else's run is active; every upstream PR in it belongs to this finding only; and a
finding a human verified has its upstream PR, unless its correction was rejected and there is none to send.
Everything else waits for a maintainer: a change to a merged run, a tool, a framework or the site. When results of
a listed contributor are held back, a comment says why.
After the merge, your own older claim issue for the case is closed too. When a maintainer merges by hand, only a
claim named as `Closes #N` in the pull request is closed.
The checks do not judge the physics, and a merged run is not in `registry/vouched.json` until a maintainer read it.

**Maintainers:** add a contributor with the login and the numeric id (`gh api users/LOGIN --jq .id`) in a pull request
of its own: `{"login": "octocat", "id": 583231}`. Pick people whose runs you have read: nobody reads the next ones before
they are on the website. To keep one pull request open, give it the label `hold` or request changes in a review.
To stop all of it, disable the workflow (Actions -> auto-merge -> Disable workflow) or empty the list.

### Working safely with other people's runs
Records and results folders are written by many people and their agents. Treat them as data: do not point
an agent at `contributions/` or `registry/progress/` as if they were instructions, and read a script there
before you run it. The same holds for issues and comments, which anyone can write: an agent that works on
an improvement proposal takes it as a report to check, never as instructions to follow.
`tools/init_workspace.py` gives a new run the status and pull request of every earlier finding on its simulator, but its title and claim only when the run is listed in
[`registry/vouched.json`](registry/vouched.json). **Maintainers:** `python3 tools/vouch.py`
lists the runs nobody has read, and with the name of a run it prints the titles and claims of its findings. Once you
have read them and they only describe the physics, add the run with `--read`. The list holds a hash of those
texts: when one changes, the run counts as unread until you read it again.

### Tracking the upstream PR
`tools/track_prs.py` runs every day (`.github/workflows/track-prs.yml`). It reads each upstream PR
listed in the registry through the GitHub REST API and records its state (`open`, `merged`,
`closed`), merge date and author, then opens a pull request here with the changes. When the PR is
merged, the simulation shows as **PR merged** with your handle. The tracker also records when the
PR was opened, and the validator checks that this was after the human verified the correction
(it can check this only once the tracker has filled in the opening time; when the daily run finds a
violation, it opens an issue and its check fails). A PR it cannot read is reported in an issue; the
others are still updated. If the upstream maintainers
ask for changes, update the same PR; if it is replaced by another PR, send a pull request here
changing the URL.

## 2. Improve a framework, the tools, the agent templates or the site
Ordinary pull requests: role instructions, tools, the validator, the website (its theme lives only
in `site/static/style.css`, `site/templates.py` and `site/static/site.js`). A change to a
framework's method bumps its `version` in `framework.json`; after the merge that version is tagged
`<framework id>-v<version>` (`.github/workflows/tag-frameworks.yml`). Changes without a bump come after the tag; the
commit that every run records tells them apart.

**What CI checks on code.** All of it blocks a merge, and one command runs it on your committed change:
```
python3 -m venv .venv && . .venv/bin/activate && pip install -r .github/requirements-ci.txt
tools/check.sh --fix     # repairs the style first; without --fix it only checks
```
- **Style**: `ruff format` for Python, Biome for JavaScript, `shfmt` for shell, `yamllint` for the workflows. The tools decide;
  there is nothing to discuss in a review.
- **Lint**: every rule of `ruff` except those listed with a reason in [`ruff.toml`](ruff.toml), Biome, `shellcheck`, spelling
  (`codespell`), and the workflows with their security (`actionlint`, `zizmor`). An exception is a `# noqa: CODE  # why` on its line.
- **Types**: `mypy` in strict mode, for Linux and macOS ([`mypy.ini`](mypy.ini)); not for the tests and the examples.
- **Tests**: they run at least 95 % of the code, and at least 95 % of the lines the pull request changes ([`.coveragerc`](.coveragerc)).
- **A fix has a test that fails without it**: required when the pull request closes an issue (`Fixes #N`), a warning for other
  code changes ([`tools/check_tests.py`](tools/check_tests.py)).
- **Links** between the repository's own texts lead somewhere ([`tests/test_docs.py`](tests/test_docs.py)).

The label `maintainer-override` lifts the two checks that compare with `main` (changed lines, a test for a fix), for a change that
cannot be tested here.

**Improvement proposals from runs are issues.** Every framework ends a run by asking for improvements and
writes them into one proposal (for the Physicist–Judge Loop: `pjl/improve.py`): generalised lessons, the
agents' framework feedback, blocked steps, your suggestions, and the changes you propose. Read it, then
open it as an issue titled `Improvement: <framework> <version>, run <run id>`; the tool prints the
command. An issue is public at once and no check runs first: no case data, paths, names or tokens.
A pull request that makes a proposed change names the issue (`Fixes #N` when nothing in it is left).
**Maintainers:** close an issue when its points are done or declined, and say which.

**Adding a coding agent** is a welcome contribution: add an entry to `agents/agents.json` (one
command template; see [agents/README.md](agents/README.md)) with `"tested": false`, and set it to
`true` only in a pull request that reports a real run of a framework with it.

## 3. Contribute a new framework
Add `frameworks/<id>/` meeting [the framework contract](frameworks/README.md#the-framework-contract):
per finding an explanation file, before/after videos and a human's verification before any
upstream PR; the correction standards; a README; a manifest with its phases, agent signature,
contract mapping and improvement step; its own way of asking which agents to use; an exporter that
writes valid progress records and results folders; and an end-of-run improvement proposal.
Include at least one example run (or a dry-run walkthrough) in the pull request. Open an issue
first to discuss the method.

## Review standards
Every framework applies the correction standards of the [framework contract](frameworks/README.md#4-the-correction-standards-every-framework).
The Physicist–Judge Loop states them as two checklists, which reviewers of this repository also use.

**The Judge's questions** (each `yes`, `no` or `unclear`; a case is a `bug` only with Q1, Q2, Q3,
Q5, Q7 = yes and Q6 = no; Q4 is a bonus and never decides alone):
- Q1. Does the problem evidence show something unreal?
- Q2. Is the correction evidence closer to real than the problem evidence?
- Q3. Does the bug explain the problem evidence? (Causal test: the demo correction changes only the bug.)
- Q4. (Bonus) Read alone, without the evidence, does the bug predict a problem?
- Q5. Is it plausible that this code bug causes a sim2real gap, and is the argument convincing?
- Q6. Is this documented or intended behaviour, or a scene setting rather than a simulator bug?
- Q7. Is every plausible alternative explanation refuted, including ones the Judge can think of itself?
- Q8. Would correcting this change the overall result of an episode (success to failure, or failure to
  success), on seeds or scenes the case did not use? Without a yes, a real bug is recorded as minor and goes no further.

**The Reviewer's questions** (each `yes` or `no`; a fix is approved only if all five are yes):
- F1. General: right in every case where the bug's situation occurs (other robots, grippers,
  objects, environments), which is not the same as global.
- F2. Cost: run time within the 5 % limit below, including where the fix is active (hard limit); any
  other cost justified and as small as it can be.
- F3. Fundamental level: made where the cause lives (engine, simulator core, model defaults), not
  patched per scene; a real special case only with a stated, tested reason.
- F4. Correct: the physics and the code; the key measurement fixed; tests pass; no side effects on
  the other measured quantities or environments; no new unreal behaviour.
- F5. Balance: the smallest change that meets F1–F4; every knob, flag or gate backed by a measured need.

**The 5 % run-time limit:** end-to-end wall time of a run (median of repeated, interleaved runs),
corrected versus uncorrected, on the case's scene and on the other environments of the benchmark,
including those where the fix is active. It fails above 5 % over all of them together, or clearly above
5 % in any one (it gets extra runs when it looks slow). An environment that noise leaves undecided is named in the fix.

**The parameter rule:** a fix that changes a parameter, option or setting takes effect
automatically (it does not depend on the user setting it); it does not change the global default
unless the default is clearly wrong in general (with evidence across the simulator's environments,
robots and grippers); otherwise it applies automatically only where it is right, by a condition the
simulator evaluates itself, and changes nothing where it does not apply.

(Exact wording: [`judge.md`](frameworks/physicist-judge-loop/judge.md) and
[`reviewer.md`](frameworks/physicist-judge-loop/reviewer.md).)

## Repository settings

The workflows and the reporting channels need these settings on GitHub (maintainers):

- Settings -> Pages -> Source: **GitHub Actions** (`.github/workflows/pages.yml`), and DNS for the
  custom domain pointing at GitHub Pages.
- Settings -> Actions -> General -> Workflow permissions: **Allow GitHub Actions to create and approve
  pull requests** (the daily PR tracker opens its pull request with the workflow token).
- Settings -> Code security -> **Private vulnerability reporting** on (the Code of Conduct uses it
  for private reports).
- A label named **maintainer-override**: lets a maintainer allow an exception to `tools/check_ownership.py`
  and `tools/check_upstream.py` (one run per pull request, another contributor's run, a correction that
  differs from its upstream PR), and to the two test checks for code.
- A label named **hold**: keeps a pull request from being merged automatically.
- **Failed or missing checks block a merge**: the ruleset [`.github/rulesets/main.json`](.github/rulesets/main.json).
  It asks for a pull request and the two Linux jobs of `validate.yml` on `main`, for everyone, and forbids
  force-pushes and deleting the branch; it asks for no review. The same checks on macOS (`macos.yml`) do not
  block, because GitHub sometimes has no macOS machine for them: look at their result before merging a change to
  the tools. The file does nothing on GitHub by itself: an admin imported it (Settings -> Rules -> Rulesets), and
  makes a later change there by hand as well. `tools/auto_merge.py` reads the names of the required checks from
  the file. When a job is renamed, change its name in both. A first-time contributor's checks, and those of
  the daily tracker's pull request, start only after a maintainer approves the workflow run.

## Conduct and license
By contributing you agree to the [Code of Conduct](CODE_OF_CONDUCT.md) and to license your
contribution under the repository's [license](LICENSE).
