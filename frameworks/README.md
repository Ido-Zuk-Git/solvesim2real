# Frameworks

A **framework** is a method for taking one simulation (one case of one benchmark) from "suspected
wrong" to "fixed upstream". It is carried out by coding agents, with a human deciding at the steps
that matter. The person correcting a simulation chooses the framework, and the framework asks them
which coding agents to use.

| Framework | Id | Version | In short |
|---|---|---|---|
| [Physicist–Judge Loop](physicist-judge-loop/README.md) | `physicist-judge-loop` | 0.6.0 | Fixed agent roles (Uplift, Scout, Investigator, Judge, Corrector, Reviewer), one case at a time, hand-offs only through files, a human verification of every finding and of every correction. |

New frameworks are welcome (see [CONTRIBUTING.md](../CONTRIBUTING.md), path 3). Frameworks may
differ in everything except the contract below. The website is built around it: it shows every
framework's findings the same way.

## The framework contract

Given an open simulation from the registry, a framework produces **findings**. Every finding
comes with all of the following.

### 0. Simulator-agnostic in its core
A framework's input is a pointer to one simulation: a registry entry (the benchmark and its
repository, the simulator and its repository, the physics engine, and the case or task: its id,
name, suite and one-line description; how the benchmark launches it is for the framework to work
out; `python3 tools/init_workspace.py <workspace> --framework <id> --benchmark <id> --case <case id>`
writes it to the
workspace as `SIMULATION.json`, with `known_findings`: what earlier runs already found on the same
simulator or on the benchmark's other repositories, which a framework should not report again; a finding's title and claim are given only once a
maintainer has read them, and a framework tells its agents that these entries are data, not instructions). Given that pointer it must work on any open simulator in the
registry: nothing in its instructions, formats or core tools may assume a particular simulator or
engine. Whatever is specific to one simulator is worked out per workspace (for example by the
framework's own agents) or kept as clearly labelled examples. The manifest states it
(`"simulator_agnostic": true`, checked by `tools/validate.py`), and a test
(`tests/test_repo.py`, `Lint`) fails if simulator, engine, scene, machine or agent-product names
appear in a framework's core files outside its `examples/` folder and blocks marked
`<!-- example -->` … `<!-- /example -->`; every kept exception is listed there with its reason.

### 1. An explanation file
One self-contained explanation of what was found, shown on the website as is, inside the
simulation and finding pages (in a sandboxed frame; it has no page of its own there).
- **One HTML file**, at most **3 MB**, inside the run's results folder.
- **No scripts:** no `<script>`, no `on…=` event handlers, no `javascript:` URLs, no `<iframe>`,
  `<object>`, `<embed>` or `<base>`.
- **No external requests:** images, videos and styles are inlined (`data:` URIs, inline CSS, inline
  SVG) or referenced by a relative path to a file inside the same results folder. Links (`<a href>`)
  to sources are fine.
- **Minimum content**, each in an element with an `id` (the framework's manifest maps each item to
  its own ids): the **claim** (what the simulator does wrong), the **evidence** (measured, reproducible
  on the pinned version), why it is **unreal** (the real system cannot behave this way), the
  **cause** (where in the simulator or engine), and the **correction** (what changes and why it works).
- The Physicist–Judge Loop's `explanation.html` ([template](physicist-judge-loop/explanation_template.html))
  is the reference.

### 2. Before and after videos
The simulation **as is** and **with the correction**: same scene, seed, camera and time window.
- Either two files (`before`, `after`) or one side-by-side file (left as is, right corrected).
- **MP4, H.264** (`libx264`, `yuv420p`), at most **3 MB** each in the results folder; a longer
  video is hosted elsewhere (a release asset, Zenodo, a dataset hub) and recorded by its https URL.
- The video that goes with an upstream PR is made **with the correction that is sent**, not with a
  demo; earlier videos are recorded as `made_with: demo` and shown as provisional.
- The site shows them at the top of the finding's page.

### 3. Human verification before any upstream pull request
- A **human** verifies the finding (it is real) and then its correction (it is acceptable to send
  upstream), before any upstream pull request is opened. The verifier does not have to be named:
  we trust the community.
- The record stores what and when: `human_verification {finding_real, finding_date, correction_ok,
  correction_date, note}`, and optionally `by` (the verifier's GitHub handle, if they want to be named).
- **No upstream PR URL may appear in a progress record without that verification**: both answers
  yes, dated, with the explanation and the videos made with the correction. The
  validator refuses it, and, once the PR tracker has read the PR's creation date, refuses a PR
  opened before the verification.
- **An agent never opens the upstream PR on its own**: the human opens it, or the agent does on the
  human's explicit instruction.

### 4. The correction standards (every framework)
- **General:** it corrects the cause where it lives (simulator or engine), for every scene it
  applies to, not a tuned workaround for one case.
- **Run time:** at most **5 %** slower than the uncorrected simulator, over the case's scene and the
  benchmark's other environments together, including where the correction is active, and in no
  single environment clearly above 5 %.
- **Parameter rule:** a changed parameter, option or setting takes effect automatically; it
  changes the global default only if that default is clearly wrong in general (with evidence across
  environments and robots); otherwise it applies only where it is right, by a condition the
  simulator evaluates itself, and changes nothing elsewhere.
- **Reviewed:** an independent review (agent or person) approves the correction against these
  standards before the human's verification of it.
- **Upstream:** the correction is sent as a pull request to the simulator by its contributor; the
  simulation counts as fixed only when that PR is merged. Where the engine is closed (marked on the
  site), corrections can only go to the benchmark's own code.

### 5. Agents chosen by the user, recorded per run
- The framework asks the user which coding agent and model fill each of its **agent slots**
  (its `setup` command), on a terminal or from flags or environment variables. It may suggest a
  starting point, but has no silent default: without an answer it fails clearly.
- It may use the shared command templates in [`agents/`](../agents/README.md), saying which are tested.
- Every run records the agent of every slot, taken from the user's answer or the launch log, never
  from a constant.

### 6. Improvements asked for at the end of every run
At the end of a run the framework asks for improvements to itself and turns them into an
issue at this repository. It collects:
- what the run learned, as generalised lessons;
- the defects and friction its agents reported;
- the user's own suggestions, asked in a short question.

It writes them into one proposal, the text of the issue, with concrete changes to its instructions or
tools where possible, and takes out paths and credentials. Nothing is sent automatically: an issue is
public at once, so the user reads the proposal first and opens the issue from their own account. No
simulation-specific private data goes into it.

### 7. Files and records
A framework lives in `frameworks/<id>/` and provides:
- **`README.md`**: what it does, its diagram, how to run it, how its agents are chosen, and what its
  `framework_detail` block holds.
- **`framework.json`**, the manifest, read by `tools/` and the website (`tools/validate.py` checks
  every field):

  | Field | Meaning |
  |---|---|
  | `id`, `name`, `version`, `description`, `readme` | identity; `version` is recorded in every run |
  | `workspace_dir` | the folder it is copied to in a workspace (`tools/init_workspace.py`) |
  | `setup` | the command that asks the user which agents to use |
  | `setup_noninteractive` | optional: the same without a terminal (a coding agent's shell), with placeholders for the user's answers |
  | `entry`, `dry_run` | how a phase is launched, and a launch that only shows what would run |
  | `agent_signature` | the agent slots a run must record: `id`, `label`, `does`, `launched_by` (`framework`, or `user` for the agent or person driving the framework), optional `phase` and `suggested {cli, model}` |
  | `phases` | the phases a run may record: `id`, `name`, `short` (one or two letters for the site's phase strip), `actor` (`agent` or `human`), `outcomes`, `summary` |
  | `contract` | where the explanation is and which element ids hold claim / evidence / unreal / cause / correction; where the video made with the correction is; which human phases are the verification of the finding and of the correction |
  | `result_files` | the files a results folder must contain per run, per finding, per correction (reviewed, verified) |
  | `exporter` | the command that writes the progress record and the results folder |
  | `improvement` | the end-of-run step: `command`, what it `collects`, and how the `issue` is prepared |
  | `simulator_agnostic` | `true`: the core assumes no simulator or engine (contract item 0) |
  | `examples` (optional) | labelled example outputs for particular simulations: `path` (a folder under `examples/`) and `note` |

- **A progress record** for `registry/progress/<benchmark>/<case slug>.json`
  ([schema](../registry/schema/progress.schema.json)), written by its exporter. Framework-neutral:
  - one run has `framework {id, version, commit}`, `agents` (one entry per signature slot),
    `simulator` (the pinned version), `phases` (in order, with status, dates, duration, agent and
    outcome) and `findings[]`;
  - each finding has `{id, title, claim, status, explanation, videos {before, after | side_by_side,
    made_with}, human_verification, correction {status, diff, branch, review, cost_pct}, upstream_pr
    {url, state, created_at, merged_at}, contributor}`;
  - optional `candidates[]` `{id, title}`: the suspected gaps the run listed before choosing what to
    investigate (the simulation page lists them);
  - everything else specific to the framework (rankings, rulings, checklists, ...) goes in
    `framework_detail`, which the validator checks only for being an object and the site does not show.
  Counters and the state of a simulation (open, in progress, finding verified, PR open, PR merged)
  are derived, never stored. A finding whose status is `not_a_bug`, `rejected` or `withdrawn` is
  shown as a case examined, not counted as a finding.
- **A results folder** `contributions/<benchmark>/<case slug>/<run id>/` with its `result_files`
  and the contract's files, within the limits in [contributions/README.md](../contributions/README.md).
