# Physicist–Judge Loop (PJL)

The first framework of [SolveSim2Real](../../README.md). Framework id `physicist-judge-loop`
(manifest: [`framework.json`](framework.json)).

Goal: pointed at one simulation of the SolveSim2Real registry (a benchmark case, its simulator and
its physics engine), find sim2real bugs in that open-source simulator (wrong modeling, absent
physics, wrong parameter) that matter, fix them, and prepare pull requests that meet the simulator's own
runtime and quality standards. A bug matters when correcting it changes the overall result of an episode (success to
failure, or failure to success): a model trained in this simulator would then succeed here and fail on the real system, or the
reverse. The corrected scene stands for reality. A flip counts also when it comes from demonstrations recorded in this simulator that
no longer fit the corrected one: a model trained there learns the same path and timing. A bug that flips no result is recorded as minor and not fixed.

**Simulator-agnostic.** Nothing in the roles, formats or core tools assumes a particular simulator
or engine. The first role (Uplift) is pointed at the simulation and works out, inside the
workspace, everything specific to it: the clone, the environment, a replayable scene, and the
small commands the later roles call (`formats.md`, "Scene commands"). The framework fixes what
those commands must produce and how they are checked, not how they work. In particular it does not
assume that the engine is a compiled binary (it may be source code inside the simulator's own
repository, as a solver written in Python or a kernel language is), that runs are bit-identical
(parallel GPU solvers often are not), or that there is one device (a simulator may run on CPU and
GPU with different code paths): the Uplift records which holds in `sim/version.json` and `SCENE.md`,
and rules 8 and 10 say what follows.
<!-- example -->
So far the loop has been run on one simulation only: robosuite Lift on MuJoCo (one
verified finding, its correction open upstream as robosuite pull request 876). The
commands its Uplift wrote are kept in [`examples/robosuite-lift/`](examples/robosuite-lift/), as
labelled example output, not part of the core. Runs on other simulators are what contributors are
invited to produce.
<!-- /example -->

Coding agents run non-interactively in fixed roles, one at a time, and hand off only through files.
A human decides twice per case: after the Judge (is the bug real, and may the Corrector build on the
demo correction) and after the Reviewer (may this fix be sent upstream). No agent opens an upstream
pull request on its own.

```mermaid
flowchart TD
  V{"Version check<br/>$UPSTREAM (SCENE.md)"} -->|"no SCENE.md yet,<br/>or upstream moved"| U["<b>Uplift</b><br/>sets up the scene and its commands,<br/>or ports them to the upstream head<br/>→ sim/version.json, baseline, SCENE.md, UPLIFT.md"]
  V -->|"pinned commit = upstream head"| S
  U -->|passed| S["<b>Scout</b><br/>surveys the current version<br/>→ candidates.md (ranked, Top line)"]
  U -->|blocked| P(["paused for the human"])
  S -->|"Top: none"| IM
  S -->|"Top: Cnn"| I["<b>Investigator</b> (Top candidate only)<br/>→ case.md, explanation.html,<br/>demo.diff, evidence/"]
  I -->|"WITHDRAWN.md or BLOCKED.md"| H
  I -->|"complete case"| J["<b>Judge</b><br/>re-runs, tries to refute, answers Q1–Q8<br/>→ ruling.md; card.html if bug that flips results"]
  J -.->|"review.md: returned once"| I
  J -->|"not a bug, minor, or BLOCKED.md"| H
  J -->|"bug, Q8 yes"| D{{"<b>Human verifies the finding</b><br/>reads card.html → verdict.md"}}
  D -->|STOP| IM
  D -->|"REJECT"| L1["Judge writes one lesson"]
  L1 --> H
  D -->|"ACCEPT · BASE yes / BASE no"| L2["Judge writes one lesson"]
  L2 --> C["<b>Corrector</b><br/>→ fix.md (with PR text), fix.diff, current.diff,<br/>evidence/key.mp4 with the fix, local branch"]
  C -->|BLOCKED.md| P
  C --> R["<b>Reviewer</b><br/>re-runs, answers F1–F5<br/>→ fix_review.md"]
  R -.->|"return (once)"| C
  R -->|approve| A["orchestrator: pjl/current.diff ← the fix's current.diff;<br/>builds the fix card (card.py --fix)"]
  A --> G{{"<b>Human verifies the correction</b><br/>reads send_card.html → send_verdict.md"}}
  G -->|"SEND"| PR["upstream PR, opened by the human<br/>(or on their explicit instruction)"]
  G -->|"HOLD: reason"| H
  G -->|"HOLD: change X<br/>(hold.py)"| C
  PR --> H
  R -->|reject| H
  H["orchestrator: one history.md entry;<br/>next round"] --> V
  IM(["<b>Improvement proposal</b> (end of the run)<br/>improve.py: lessons, framework_feedback, your suggestions<br/>→ an issue at SolveSim2Real, only on your go-ahead"])
```
Solid arrows are hand-offs, dotted arrows the single allowed return. After a return the Judge (or
Reviewer) rules finally and cannot return again. A blocked Scout or Reviewer also pauses the loop
for the human; `STOP` ends it at any time.

## Using this framework
This folder is copied into a **workspace** as `pjl/` (every path below is written that way; the
role files say `pjl/<role>.md`), next to the shared agent layer `agents/`. A workspace holds one
simulation: the pointer `SIMULATION.json` (a registry entry: the benchmark, its repository and
website, its simulator and engine, and the case: its id, name, suite and one-line description; how
the benchmark launches the case is for the Uplift to work out). From a checkout of the SolveSim2Real repository:
```
python3 tools/init_workspace.py ../my-workspace --framework physicist-judge-loop \
    --benchmark <benchmark id> --case <case id>          # writes SIMULATION.json; asks which agents to use
cd ../my-workspace
python3 pjl/launch.py uplift --dry-run                   # shows agent, argv and prompt
python3 pjl/launch.py uplift                             # sets up the scene; then follow "Order of a round"
```
Machine requirements, memory caps and settings: "Requirements" and "Workspace settings" below.
Results go back to the SolveSim2Real repository as described in
[`CONTRIBUTING.md`](../../CONTRIBUTING.md).

The loop always runs on the newest upstream version of the simulator (rule 9): a correction made
on an old version is not helpful. A scene made on an older version is first uplifted to it.
The loop works one case at a time, so that related bugs are handled together and every
fix is built on the fixes before it.

## Roles
- **Uplift** (`uplift.md`): set up and keep up. Before round 01 it is pointed at the simulation
  (`SIMULATION.json`): clones the simulator's upstream head, builds the environment with the newest
  engine release its declaration allows, writes the scene (a replayable episode of the case) and the
  scene commands, checks them (determinism, a diff changes the hash, videos) and sets the baseline.
  When upstream has moved it runs again: ports the scene (its own code only), compares behaviour old
  vs new and carries the approved fixes. Writes `sim/version.json`, `UPLIFT.md` and `SCENE.md`. It
  may start from an example in `examples/` when the simulator matches. The loop does not start until
  it has passed.
- **Scout** (`scout.md`): surveys the current version, writes a ranked `pjl/candidates.md` with
  related suspicions merged into one candidate, and names the Top one. Builds no cases.
- **Investigator** (`investigator.md`): only for the Top candidate. Works it into a complete case,
  or withdraws it (`WITHDRAWN.md`). A withdrawal is a good outcome.
- **Judge** (`judge.md`): re-runs the case, tries to refute it, checks the explanation and the
  sources, answers Q1–Q8, rules; if `bug` and Q8 = yes, builds `card.html`. After the human verdict, writes
  one lesson.
- **Human**: reads `card.html` (claim, videos from every camera, the explanation, the eight marks,
  and the section "Proposed correction (used for the 'corrected' video)": the full `demo.diff`
  and the case's short description of it). Decides whether the bug is real and whether the demo
  correction is an acceptable base for the Corrector. Replies with exactly one of:
  ```
  ACCEPT <id> | BASE yes[: <reason>]
  ACCEPT <id> | BASE no: <reason>
  REJECT <id>: <reason>
  STOP
  ```
  `BASE yes`: the demo correction is the accepted starting point (still to be made general and
  measured); an optional one-line `: <reason>` grounds the Judge's lesson. `BASE no: <reason>`: the
  Corrector must not build on it. `STOP` ends the loop at any time.
- **Human, again** (after the Reviewer approves): reads the fix card (`send_card.html`: the
  before/after video made with the fix, the explanation, `fix.diff`, F1–F5, the cost, the PR text)
  and replies `SEND <fix-id>` or `HOLD <fix-id>: <reason>`. Only after `SEND` may the upstream PR be
  opened, by the human or on their explicit instruction.
- **Corrector** (`corrector.md`): after each ACCEPT. Writes the fix at the most fundamental level
  where the cause lives (simulator or engine), general, measured for run time (at most the run-time
  limit, default 5 %, above the uncorrected simulator) and memory, with its PR text, checked against the fixes already
  approved. A parameter fix applies automatically, only where it is right. Never pushes.
- **Reviewer** (`reviewer.md`): after the Corrector. Re-runs what it needs and answers F1–F5
  (general, cost, fundamental level, correct, balance); approves, returns once, or rejects.

## How it runs
**Safety.** Each role runs unattended, with shell and web access and without asking before it acts
(agents/README.md). Run the workspace in a container, a virtual machine or a separate user account
that holds none of your other files or credentials.

Each role is a separate, fresh coding-agent process, started from the working directory by
```
python3 pjl/launch.py ROLE [--case ID] [--fix ID] [--note "TEXT"] [--agent ID --model M] [--dry-run]
```
ROLE is `uplift`, `scout`, `investigator`, `judge`, `corrector` or `reviewer`. The agent gets only
this prompt: "You are the <Role> for the Physicist–Judge Loop. Workspace: <dir>. Read pjl/<role>.md
and follow it exactly." plus `Case: <id>.`, `Fix: <id>.` and the note, if given, and fixed closing
sentences: stop every background job you started before the final message (an agent CLI does not exit
while one of its background jobs runs), end with one short paragraph, then one line
`framework_feedback: ...` (what in these instructions or tools slowed you down or was wrong, or none). It has no memory of
earlier launches: every hand-off is a file, and each role file says what to read. A "return"
(Judge → Investigator, Reviewer → Corrector) is a new launch of that role, which finds the review
file; never a resumed conversation.

Each role can run on any coding agent with a non-interactive mode; the user chooses, per agent
slot (see "Agents" below). One role runs at a time. No role relies on features of a particular agent. Per launch, in `pjl/logs/`: the
transcript `<role>-<NN>.jsonl` (or `.log`), the final message `<role>-<NN>.txt`, and one timing
line in `launches.jsonl` (role, case/fix, the Scout's round, agent, model, whether its template is tested, start, end, seconds, exit code, cost and
tokens when the agent reports them; the progress record in the SolveSim2Real registry is built from it).

The **orchestrator** (a human, or any agent) only: checks the version at the start of each round,
launches the roles in order, reads the files they leave, shows `card.html` to the human and writes
the reply to `verdict.md`, builds and shows the fix card after an approval and writes the reply to
`send_verdict.md`, appends to `pjl/history.md`, renames `pjl/candidates.md`, copies
`pjl/current.diff`, and at the end of the run runs `pjl/improve.py` (asking the user for their
suggestions). It opens an upstream PR only on the human's explicit instruction after `SEND`. It does
no role's work.

## The SolveSim2Real framework contract, in this framework
| Contract item | Here |
|---|---|
| One finding | one case, `pjl/cases/<scene>-RNN/`; its correction is the fix of the same round |
| Explanation file | `explanation.html` of the case (Investigator, from `explanation_template.html`; checked by the Judge and by a first-year reader test): written for a first-year student; the scene map (Figure 1) in `#map`, the argument's steps in `#roadmap`, the claim and evidence in `#see`, why it is unreal in `#physics`, the cause in `#gap`, the correction in `#fix`; derivations in expandable steps; self-contained, no scripts |
| Before / after videos | `pjl/fixes/<fix-id>/evidence/key.mp4`, as is (left) and with the fix (right), made by the Corrector with the same camera, seed and time window as the case; until then the case's `evidence/key.mp4` (demo correction) is shown as provisional |
| Human verification | the finding: `verdict.md` (`ACCEPT`); the correction: `send_verdict.md` (`SEND`); `pjl/export.py --verifier <GitHub user>` may name the verifier (optional) |
| Upstream PR | never opened by an agent on its own; only after `SEND` |
| Improvements | `pjl/improve.py` at the end of a run; each proposal is a GitHub issue the user opens |

## Agents
The framework's **agent signature** (`agent_signature` in [`framework.json`](framework.json)) lists
the agent slots a run records; the website shows one line per slot. Suggestions are only a starting
point; you are asked for every slot.

| Slot | Started by | What it does |
|---|---|---|
| Orchestrator | you | Checks the version, launches the roles in order, reads their files, shows the card, writes `verdict.md` and `history.md`. Any agent session you work with (or yourself: `human`). |
| Uplift | `launch.py` | Sets up the scene and its commands; ports them to the upstream head; pins the version and a baseline. |
| Scout | `launch.py` | Ranks candidate sim-to-real bugs. |
| Investigator | `launch.py` | Works the Top candidate into a case, or withdraws it. |
| Judge | `launch.py` | Tries to refute the case; Q1–Q8; ruling; one lesson. |
| Corrector | `launch.py` | Writes the general upstream fix and its PR text. |
| Reviewer | `launch.py` | Re-runs the fix; F1–F5; approve, return once, reject. |

The suggested agent and model per slot are in `framework.json` (`agent_signature`, `suggested`).

Choosing (from the workspace root; `init_workspace.py` starts the first one for you):
```
python3 pjl/choose_agents.py                       # asks on a terminal, showing the suggestions
python3 pjl/choose_agents.py --accept-suggestions --slot orchestrator=<agent id>:<model>
python3 pjl/choose_agents.py --all <agent id>:<model> --slot judge=<other agent id>:<model> --slot orchestrator=human
python3 pjl/choose_agents.py --template mycli='mycli --model {model} {prompt}' --all mycli:<model> --slot orchestrator=human
python3 pjl/choose_agents.py --show                # the current choice
```
or, without a terminal, the same flags (a coding agent's shell has none: it asks you, then runs
`choose_agents.py --all <agent id>:<model> --slot orchestrator=<agent id>:<model>|human`), or the
environment variable `PJL_AGENTS="all=<agent id>:<model>,orchestrator=human"`, which only
`choose_agents.py` reads (`launch.py` does not). The answer is saved
in `pjl/agent_choice.json`; run `choose_agents.py` again to change it. For one launch only:
`launch.py ROLE --agent ID --model M`, or `$PJL_AGENT`/`$PJL_MODEL`. With no choice and no terminal,
`launch.py` refuses to start (exit 2); there is no silent default.

The command template of each agent CLI comes from the shared library `agents/agents.json`
(`python3 agents/agentlib.py list` shows each template and whether it is **tested** on real runs;
`launch.py --dry-run` says so for the chosen one). The orchestrator is never started by the framework, so its slot is
recorded from your answer, and the role slots from `launches.jsonl`.

## Order of a round
NN counts rounds from 01.
0. Version check: if there is no `SCENE.md` yet, `launch.py uplift` (setup). Otherwise run
   `$UPSTREAM` from `SCENE.md` `## commands` (one JSON line; `"moved": true` when the simulator's
   upstream head or any companion's upstream head is no longer its pinned commit); if moved:
   `launch.py uplift`. Go on only if `## outcome` in `UPLIFT.md` is `passed`, else the loop pauses
   for the human.
1. `launch.py scout --note "Round NN."`; it writes `pjl/candidates.md`. If its Top line says
   `none`, the loop stops. If the Scout is launched again in the same round, keep the same
   `Round NN.` in the note: the progress record takes the round from it.
   When you know of findings that `known_findings` in `SIMULATION.json` does not have yet (your own parallel runs, not merged),
   add them to that list before the launch, one entry each in the same form (`id`, `benchmark`, `case`, `run`, `title`, `claim`,
   `status`, `upstream_pr`) plus `"unmerged": true`. When one comes up after the Scout has finished, add it and launch the
   Scout again in the same round, with a second sentence in the note: "known_findings has new entries: check the candidates
   against them."
2. Create `pjl/cases/<scene>-RNN/`, copy `pjl/current.diff` into it as `base.diff` (an empty file
   if there is no `pjl/current.diff`), then `launch.py investigator --case <scene>-RNN`.
3. If the case is complete (not withdrawn, not blocked): `launch.py judge --case <scene>-RNN`. If
   it wrote `review.md` and no `ruling.md` (the case is returned): `launch.py investigator --case
   <scene>-RNN` once, then `launch.py judge --case <scene>-RNN` again; it rules.
4. If `## overall` in `ruling.md` is `bug` and Q8 is `yes` (any other Q8: outcome `minor`, step 7): show `card.html`; write the human's reply verbatim to
   `<casedir>/verdict.md` (on `STOP` the loop stops here); then `launch.py judge --case
   <scene>-RNN`, which writes one lesson.
5. If ACCEPT: `launch.py corrector --case <scene>-RNN`; it ends with `pjl/fixes/<scene>-FNN/`, a
   local branch and PR text. Then `launch.py reviewer --fix <scene>-FNN`. If `## outcome` in
   `fix_review.md` is `return`: `launch.py corrector --case <scene>-RNN` once, then `launch.py
   reviewer --fix <scene>-FNN` again; it approves or rejects.
6. On `approve`: copy `pjl/fixes/<scene>-FNN/current.diff` to `pjl/current.diff`; build the fix
   card (`python3 pjl/card.py --fix pjl/fixes/<scene>-FNN`), show `send_card.html`, and write the
   human's reply verbatim to `pjl/fixes/<scene>-FNN/send_verdict.md`. On `SEND`, the upstream PR
   may be opened, by the human or on their explicit instruction (branch `pjl/<scene>-FNN`, the PR
   text of `fix.md`; first check that its commits carry the human's name, not a placeholder, and no tool credit lines they do not want). On `HOLD`, nothing is sent.
   When the human's reason names something to change, run `python3 pjl/hold.py --fix <scene>-FNN` (ask them when it is unclear
   whether they want a change): it opens the fix again and puts `pjl/current.diff` back. Then `launch.py corrector --case
   <scene>-RNN`, `launch.py reviewer --fix <scene>-FNN`, and this step again with a new card. This does not use up the
   fix's return, and no new round starts in between. On `reject`: `pjl/current.diff` stays as it is.
7. Append the round's entry to `pjl/history.md` (`formats.md`), rename `pjl/candidates.md` to
   `pjl/candidates.round-NN.md`, and start round NN+1.
8. When the loop stops: `python3 pjl/improve.py [--contributor <GitHub user>]`. It asks the user what should change in the
   framework and writes `pjl/improvement.md` (lessons without case ids, the roles'
   `framework_feedback`, `BLOCKED.md` reasons, the user's suggestions), the text of an issue at
   SolveSim2Real. The user reads and edits it. The issue is public at once, so it is opened only if they
   choose to, from their own account, with the command that `improve.py` printed (its `--recheck`
   cleans the edited text once more).
9. Export the run, at this or any earlier stop (only candidates, a case ruled not a bug or rejected,
   a verified finding without a fix, an approved fix, a fix sent upstream), from the workspace root:
   `python3 pjl/export.py --repo <your SolveSim2Real checkout> --benchmark <id> --case <case id>
   --contributor <GitHub user> [--verifier <GitHub user>] [--pr <fix id>=<upstream PR URL>]`, with
   `--ended` when the human stopped the run for good (otherwise its case stays taken); then
   `python3 tools/validate.py` in the checkout, and a pull request there (CONTRIBUTING.md) that holds this
   run and nothing else: the exporter prints the commands for its branch.

The loop stops when the Scout finds no candidate worth a case, or the human says stop. A blocked
Uplift, Scout, Corrector or Reviewer pauses the loop for the human; a blocked Investigator or Judge
ends the round with outcome `blocked`.

Budgets per role: `budget_minutes` in `pjl/config.json` (defaults: Uplift 90, Scout 75,
Investigator 60 minutes per round; none set for the others). A role keeps its budget itself and may
need more; `launch.py` stops one that still runs after 3 times its budget (`hard_limit_minutes`,
"Workspace settings").

Two records, both append only: `pjl/history.md` says what happened (one entry per round: the
candidate, its parts, the outcome, the reason, the fix and its review outcome), so the next Scout
knows what was tried. `pjl/lessons.md` says what to do differently (one general rule per human
verdict, written by the Judge; and one per fix review when it teaches something general, written
by the Reviewer), for every role.

## Rules (every role)
1. The code is the ground truth for what the simulator computes.
2. Every number comes from a command you ran (give the command) or a cited source (URL and what
   was read there). A number with neither is labelled an estimate, with its basis.
3. A video frame or plot is only a pointer; confirm it with a measurement on logged state.
4. A correction changes only simulator or engine code, never the scene, its fixed inputs, or
   the tools. Only the Uplift changes the scene's code, and only to port it to a new version.
5. If you cannot do something, write `BLOCKED.md` in your own directory (`pjl/scout/`, the case
   directory, or the fix directory; the Uplift: `UPLIFT.md` with outcome `blocked`) saying why;
   never invent content.
6. Heavy jobs share the machine-wide slots: `$PJL_SLOTS` of them, by default 1, so one job at a time;
   a `PJL_SLOTS` value set in the environment overrides that default (check `${PJL_SLOTS:-1}`). `$RUN` and
   `$VIDEO` take a slot and cap their own memory; just call them (they may wait for one). With more slots, runs that are
   not timed may go in parallel, at most `$PJL_SLOTS` at once (`flip.py --jobs`); a deterministic scene gives the same
   bits. A role's own multi-process scripts count toward the `$PJL_SLOTS` budget too: never run more heavy workers in
   parallel than `$PJL_SLOTS` allows. A timing run (`cost.py`) always runs alone. Only the user raises `$PJL_SLOTS` ("Requirements", memory settings);
   say so in your feedback when one slot held you up. Run any heavy script, build or install of your own through
   `pjl/capped.sh`, and never while another heavy job of yours is running. Do not sit and wait for a long run: queue what needs no decision in one background script and do the writing
   meanwhile; only timing runs need the machine to themselves. Before your final message, stop every background process you started.
7. Never edit `sim/<simulator>/`, the shared reference (only the Uplift fetches into it and checks
   out the new pinned commit). Make your own clone with `$CLONE` (see Tools).
8. Scope: cases are found and shown in the code the run loads from the export: the simulator's own
   code, model files and model options, and the engine's code too when `engine_in_export` in
   `sim/version.json` is true (the engine is source in the simulator's repository, loaded or
   compiled at run time from the export, so a diff changes it like any other code). When it is
   false, the environment runs the engine as a released binary package, and a suspicion inside
   the engine's compiled code that cannot be probed through the export goes under `## Parked` in
   `pjl/candidates.md`; the engine is open source, though: the Corrector must consider an
   engine-level fix, and prepares one against the engine's upstream repository when that is where
   the cause lives (`corrector.md`). A documented, intended engine behaviour is not an engine bug;
   then the fundamental level is the simulator's own core and defaults.
9. The loop always runs on the newest upstream version of the simulator: the head of the
   simulator's upstream default branch at the time the loop starts, with the newest released
   engine version that this simulator version supports (its own dependency pin decides). That
   head is the loop's pinned commit (`sim/version.json`), and fixes are written directly against
   it. A scene made on an older version is first uplifted (`uplift.md`); the loop does not
   start until the uplift has passed. If upstream has moved at the start of a round, the uplift
   runs again before that round.
10. Repeats and devices. When `deterministic` in `sim/version.json` is false (the simulator itself
   gives different results from run to run, for example through parallel floating-point
   reductions; `SCENE.md` gives the measured spread), one run is an anecdote: every comparison
   (as is vs corrected, a probe, the cost, generality) uses at least `repeats` runs per side
   (`pjl/config.json`, default 5) and reports the median and the range, and a difference counts
   only where it lies outside the as-is range. The run runs on the device in `sim/version.json`
   (`device`); `SCENE.md` lists what the simulator cannot run there. A behaviour shown on one
   device, or in one device's code path, is a finding of that path: say which device it was shown
   on, and whether the other path shares the code that causes it.

## Working directory and paths
The **working directory** (the workspace) is the directory that contains `pjl/`. Run every command
from it.
```
pjl/                   this framework: docs, core tools (lib/common.py, capped.sh), records, candidates, cases/, fixes/, logs/
SIMULATION.json        the pointer to the simulation, and the findings already known on its simulator (init_workspace.py, from the registry): read only
cases/<scene>/         the scene (Uplift): read it, never edit it (Uplift: rule 4)
sim/<simulator>/       READ-ONLY reference clone of the simulator, checked out at the pinned commit
sim/tools/             the scene commands (Uplift; SCENE.md, ## commands)
sim/version.json       the pinned version (formats.md): upstream repo and branch, commit, engine and version, interpreter, baseline
sim/env-<c12>/         the environment of that version (c12 = first 12 hex of its commit; the name is the Uplift's choice)
sim/baseline-<c12>.json  state hash per seed of the scene on that commit
sim/version.old.json   the version before the last uplift (the Uplift's comparison)
sim/uplift/<c12>/      the Uplift's work: old and new runs, comparison, checks
SCENE.md               the scene on the pinned version: description, log, simulator notes, ## commands
UPLIFT.md              the last setup or uplift: versions, checks, scene changes, behaviour old vs new, outcome
```
`sim/`, `cases/`, `SCENE.md` and `UPLIFT.md` are written only by the Uplift.

You may read: everything in the working directory; the web. Outside the working directory you
may only run the system tools the workspace uses ("Requirements": `python3`, `git`, the memory-cap
mechanism, the video tools, the headless browser, an optional PDF text tool, and the package tools the Uplift used), and
the Uplift may also run (not change) the interpreter named in `sim/version.old.json`. Do not browse other directories (other workspaces, the
SolveSim2Real repository checkout this framework was copied from). The simulator source to read is `sim/<simulator>/`; the
environment holds only its dependencies.

Write only inside the workspace: save downloaded web sources (datasheets, manuals, papers) and
scratch scripts in your role's run directory (for example `<casedir>/runs/judge/sources/` or
`pjl/scout/runs/rNN/`), never in an external scratch or temp folder. The only writes outside the
workspace are those managed by the core and scene tools themselves: the machine-wide slot and
render lock files (`$PJL_SLOT_DIR`, `$PJL_LOCK_DIR`, defaulting to the system temp directory),
`render.py`'s temporary browser profile (`pjl-render-*` in the system temp directory), and,
where a scene command caches patched simulator exports outside the workspace, `$PJL_TMP` (set
`$PJL_TMP` to a path inside the workspace if the host restricts writes outside it).

On the web, search freely for the real hardware (manufacturer datasheets, manuals, official
description files), material properties, standards, physics references and papers, and the
simulator's and the engine's own documentation, issues and pull requests.

## Tools
```
# the scene commands: set them as SCENE.md, ## commands, says
RUN=...  CLONE=...  VIDEO=...  UPSTREAM=...  PY=...
CAPPED=pjl/capped.sh                 # CAP=6G $CAPPED <command>: memory cap (default 8G, never above $PJL_CAP_MAX)
```
Run from the working directory.

**Shell note (macOS / zsh and aliases).** Multi-word command variables (`$RUN`, `$CLONE`, `$VIDEO`,
`$UPSTREAM`, such as `"python3 sim/tools/run.py"`), unquoted globs, and exported shell functions
(`export -f`) fail in `zsh` (unlike `bash`, `zsh` does not word-split unquoted variables and throws
on unmatched globs). On macOS or any `zsh` shell, run multi-command scripts — including `reproduce`
blocks and your own helper or queue scripts — under `bash` (`bash -e ...`), or invoke command
variables via shell functions, arrays, or `${=RUN}`. Interactive shell aliases (`cp -i`, `mv -i`,
`rm -i`) also hang unattended roles: always bypass aliases with `command cp -f`, `command mv -f`,
and `/bin/rm` with exact paths.

**The pinned version.** `sim/version.json` (written by the Uplift; fields in `formats.md`) names the
pinned commit, the upstream head at the last uplift. The scene commands read it and fail (exit 7)
without it; there is no fallback to an older version. `$PJL_VERSION` names another such file (the
Uplift uses it, and a Corrector whose fix is in a companion repository). `companions` lists further repositories the scene uses,
such as the benchmark's own; the cause of a bug, and its fix, can be there. `$UPSTREAM` tells whether upstream has moved.

**The current version.** `pjl/current.diff` is one cumulative diff from the pinned commit to the
current version (the pinned commit plus every approved fix). Only the orchestrator changes it, by
copying `pjl/fixes/<fix-id>/current.diff` after the Reviewer approves that fix, and the Uplift, which
carries it onto a new pinned commit. If it is absent or empty, the current version is the pinned commit.

**The scene commands** (`$RUN`, `$CLONE`, `$VIDEO`, `$UPSTREAM`, `$PY`): what each takes and
produces, and how the Uplift checks them, is in `formats.md`, "Scene commands". In short:
- `$RUN --seed N --out DIR [--base B] [--diff F] [--no-log]` runs the scene for seed N (the seeds:
  `SCENE.md`). `--base B`: the version to run, as a cumulative diff against the pinned commit
  (default `pjl/current.diff`; `--base none` runs the pinned commit). A case always passes its own
  `--base <casedir>/base.diff`, so its commands stay valid after later fixes. `--diff F`: a diff
  made in your own clone, applied on top of the base; edits in a working tree have no effect unless
  passed this way. Output: `DIR/run.json` (state hash, `matches_baseline`, `scene_metrics`, `wall_s`,
  `peak_rss_mb`, `export`, ...) and, unless `--no-log`, a self-describing full-state log in `DIR/log/`
  (`SCENE.md`, `## log`, says how to load it). Compare run time and memory with `wall_s` and `peak_rss_mb`.
- `$CLONE DIR [--base B]` is the only way to make your own clone of the simulator, with the tag
  `pjl-pinned` on the pinned commit and `pjl-base` on the base. Edit files in your clone and never
  commit; then
  ```
  git -C DIR add -A && git -C DIR diff --cached pjl-base > F      # your change, for --diff F
  git -C DIR add -A && git -C DIR diff --cached pjl-pinned > F    # base + your change, cumulative
  git -C DIR reset --hard pjl-base                                # between experiments: discard your edits
  ```
  Where a scene's own notes describe other ways (a throw-away clone, guarded switches), they do not
  apply to PJL.
- `$VIDEO LOG [LOG2] --out x.mp4 [--cam C] [--t0 S] [--t1 S] [--slow K] [--labels A B]`, or
  `--angles DIR` for every camera: one run, or two side by side aligned on simulation time, each
  rendered from its own log. Cameras: `SCENE.md`.
- `$PY`: the environment's interpreter, for your own scripts.

**Shared measurements** (each `--help` gives the options and the rule; do not write your own version):
```
python3 pjl/flip.py --out DIR --fix F.diff --harmless UP.diff --harmless DOWN.diff --seeds 0-9 [--base B]     # does correcting this change the result?
python3 pjl/flip.py --out DIR --push NAME=P.diff --push ... --seeds 0-9 [--base B]                           # which changes decide the result at all?
python3 pjl/cost.py --out DIR --fix F.diff --env "scene=$RUN ... {fix}" --env "NAME=CMD ... {fix}"            # is the run time within the limit?
python3 pjl/suite.py --repo CLONE --rev REV --against REV0 --py PY [--sample N --new TEST]                    # which upstream tests change?
python3 pjl/reproduce.py CASEDIR [--out DIR]                                                                 # does `## reproduce` make the evidence?
```
`flip.py` compares the correction with a harmless change (the same parameters moved about 5 %): some scenes flip at any touch,
and only flips beyond that count. Variants with seeds of their own go into one call: `--scene LABEL=CMD@12-23`. `flip.py` and
`cost.py` stop as soon as the answer is clear; both, and `suite.py`, keep results (`pjl/cache/`), so that no role repeats
another's runs. A suite that does not fit in memory runs in parts: `suite.py --split file`, or `--split test`.
The seeds of a scene, and of each variant, are split in thirds: the first for the Scout and for settling the correction, the
middle for the Investigator's flip test, the last for the Judge's, plus a reserve seed set (or deterministic seed-generator
command) held for Judge extensions. `SCENE.md` gives the split, which the Uplift balanced
before any flip test; nobody changes it later.

**`python3 pjl/card.py CASEDIR`** builds `CASEDIR/card.html`: claim, lead clip, angle videos, the embedded
`explanation.html`, parts, sources, the eight marks, the proposed correction (`demo.diff` in full and
`## demo_correction`), reply buttons (reply formats and parsing rules: `pjl/formats.md`).

**`python3 pjl/hold.py --fix <fix id>`** opens an approved fix again after a `HOLD` that asks for a change (Loop, step 6).

**`python3 pjl/card.py --fix FIXDIR`** builds `FIXDIR/send_card.html`, the fix card for the second human
verification: the video made with the fix, `fix.diff` (or `send.diff` and its stand-in), F1–F5, the cost, the level, the PR text, the
case's explanation, and SEND / HOLD buttons.

**`python3 pjl/render.py PAGE.html --out DIR [--width 1100] [--phone] [--dark] [--at S ...] [--select [CSS]]`** renders an HTML
page (`explanation.html`, `card.html`) with a headless browser, so that you can look at it; there is no other way to see
what a page looks like. Open the PNGs with an image reader.
Every render first removes the `page_*.png` and `el_*.png` of an earlier one from DIR: give each render whose images you
want to keep (`--dark`, `--phone`, another `--at`) its own `--out` folder.
- `DIR/page_01.png`, `page_02.png`, ...: the full page in tiles of at most 1600 px height, top to bottom.
- `--phone`: 400 px wide (default 1100, or `--width W`). `--dark`: dark colour scheme (`prefers-color-scheme: dark`).
- `--at 0 1.5 3`: freezes every SVG and CSS animation at exactly those seconds after load and writes `page_t<S>_NN.png`
  per time (an mp4 in a `<video>` is not played). Without `--at` the page is captured once, with animations running.
- `--select [CSS]`: one extra PNG per matching element, `el_<order>_<tag>_<id>.png`; the default selector is every figure, every
  equation (`.eq`) and every svg outside a figure. Open each figure's PNG: that is the view in which to check labels.
- Prints one JSON line: files, page height, `horizontal_overflow` (wider than the viewport: a phone-width defect),
  console errors, failed requests (a missing image shows up here). Host names do not resolve for the page, so it loads nothing by name (an IP address is not blocked), and the browser runs without its sandbox: render only your own run's pages.
- It caps itself (`$PJL_CAP_RENDER`), refuses to start under `$PJL_MIN_FREE_MB` available, and runs one at a time.
  The browser it needs: "Requirements". Fonts differ between machines, so line breaks differ slightly.

**`python3 pjl/launch.py ROLE [--case ID] [--fix ID] [--note "TEXT"]`** starts one role (see How it runs).

**Your own scripts.** A script that runs the scene or the simulator's other environments on a
given base and diff uses the `export` of a `run.json` made with that base and diff, run by `$PY`
under `$CAPPED`; `SCENE.md` says how to make the simulator load from an export.

## Requirements
Defaults, each with a setting or a fallback where a tool is absent. Set the environment variables in
the shell that starts `launch.py` (agents inherit them).
- **Operating system:** Linux or macOS. The tools lock with Python's `fcntl.flock`, on both; for
  available memory (`pjl/lib/common.py`, `memfree_mb`), Linux reads `/proc/meminfo`
  (`MemAvailable`) and macOS falls back to `vm_stat` (free, inactive and speculative pages). On
  macOS, set `PJL_CAP_MODE=none` (no systemd user session), and set `PJL_FFMPEG` if `ffmpeg` is not
  on `PATH`. macOS can hold every job of an agent that a desktop app started at background priority (`ps -o pri= -p <pid>`
  shows 4 instead of 31): runs then take 10 to 40 times longer. The tools warn, and `cost.py` stops. It ends by itself, or
  start the agents from a terminal window.
- **`python3`** (3.9 or newer, standard library only) for the core tools; `git`; `tar`.
- **Memory caps** (`pjl/capped.sh`): by default a transient systemd user scope with a memory and swap
  limit. Where there is no systemd user session (including macOS), `PJL_CAP_MODE=none` runs jobs
  without a cap (you then own the risk).
- **Video tools:** `ffmpeg` with an H.264 encoder (`libx264`), found on `PATH` or at `$PJL_FFMPEG`,
  and `ffprobe` on `PATH` to inspect duration, dimensions and codec (packages that bundle `ffmpeg`
  without `ffprobe` are not enough; without `ffmpeg` no videos can be made and the Uplift's checks
  fail).
- **Headless browser** for `render.py`: a Chromium-family browser at `$PJL_CHROME`, else the newest one in
  this user's Playwright browser cache, else, on macOS, a standard app of that family
  (such as Google Chrome) in `/Applications` or `~/Applications`. On Linux, shared libraries or math
  fonts the system lacks may be unpacked without root into `pjl/.render-libs/root` (git-ignored;
  for example with `apt-get download <package>` and `dpkg -x <deb> pjl/.render-libs/root` on Debian-family systems; a bare Linux system usually lacks `libnss3` and `libnspr4`); without the math fonts, Greek
  letters in MathML may show as boxes.
- **PDF text tool (optional):** a command-line PDF reader such as `pdftotext` (or `pdftoppm`) on
  `PATH`, so roles can read manufacturer datasheets and manuals published as PDF.
- **Whatever the simulator needs** (a package manager, a GPU, gated assets): the Uplift finds out,
  records it in `UPLIFT.md`, and stops with `blocked` if the machine lacks it. A simulator that runs
  on more than one device (CPU, GPU) is set up on the one this machine has, if the case runs there:
  the Uplift records the device and what the simulator cannot run on it (features, solver modes),
  and blocks only if the case cannot run at all. Memory caps bound host memory, not GPU memory.

Memory settings (defaults):
```
PJL_MIN_FREE_MB=4096   heavy tools refuse to start below this much available memory
PJL_CAP_SIM=4G         cap of one simulation or video render (the scene commands)
PJL_CAP_RENDER=2G      cap of render.py's headless browser
PJL_CAP_MAX=12G        capped.sh refuses any larger CAP (default CAP for your own jobs: 8G, or this when it is less)
PJL_CAP_SWAP=2G        swap allowed on top of a cap
PJL_CAP_MODE=systemd   or none: no cap
PJL_SLOTS=1            default heavy jobs at once, machine-wide; an environment PJL_SLOTS overrides it and
                       applies to a role's own multi-process scripts too (flock in $PJL_SLOT_DIR, default
                       <system temp dir>/pjl-slots; pjl/lib/common.py acquire_slot)
PJL_LOCK_DIR           where render.py keeps its lock (default: the system temp directory)
```
Fit them to the machine: never let `PJL_SLOTS × PJL_CAP_SIM` plus the agent itself exceed free
memory; with more memory, raise `PJL_CAP_MAX` and `PJL_SLOTS` together.

## Workspace settings
`pjl/config.json` holds the defaults a workspace may change: `known_answer_tests` (a trial, off: the Scout first runs small tests with a known answer), the time budget of each role
(`budget_minutes`), the minutes after which a role that still runs is stopped, as it probably hangs (`hard_limit_minutes`:
per role, also `reader`; null = never; default 3 times the budget, never without one; the exit code is then 124), the run-time limit of a fix (`runtime_limit_pct`, default 5), the number of
seeds of a cost measurement (`cost_seeds`; a scene with fewer seeds repeats them) and of a flip test (`flip_seeds`), the number of runs
per side of a comparison in a non-deterministic scene (`repeats`, rule 10), and of the Uplift's logged comparison
(`uplift_logged_seeds`), the size limit of a video, the
prose limit of an explanation, the agent and model of the first-year reader test (`reader`), and the language of the written records. The roles read it; the numbers in the role files are these defaults.

## Layout
```
pjl/framework.json         the framework manifest (id, version, phases, agent signature) read by the SolveSim2Real tools
pjl/choose_agents.py       asks which agent and model fills each slot; writes pjl/agent_choice.json
pjl/agent_choice.json      the choice (not copied by init_workspace; one per workspace)
pjl/export.py              builds the progress record (findings) and results folder for a SolveSim2Real pull request
pjl/improve.py             end of a run: the improvement proposal, the text of an issue at SolveSim2Real
pjl/improvement.md         improve.py: the proposal (read and edit it before sending)
pjl/flip.py, cost.py, suite.py  the shared measurements (Tools); kept results in pjl/cache/
pjl/reproduce.py           runs a case's reproduce block in a clean copy and compares what it writes
pjl/config.json            workspace settings (budgets, limits, language); see "Workspace settings"
pjl/reader.py, reader.md   the first-year reader test of an explanation (a small model reads the rendered page)
pjl/examples/explanations/  worked example explanations besides the template (incline; spring with explicit Euler)
pjl/examples/              labelled example output of the Uplift for simulations already run (not part of the core)
pjl/current.diff           orchestrator: the current version, cumulative from the pinned commit (Uplift: carried to a new pin)
pjl/history.md             orchestrator: one entry per round, append only
pjl/lessons.md             Judge and Reviewer: one-line lessons, append only
pjl/candidates.md          Scout: this round's ranked candidates, then ## Parked
pjl/candidates.round-NN.md earlier rounds' candidates (renamed by the orchestrator)
pjl/logs/                  launch.py: transcripts, final messages, launches.jsonl
pjl/scout/runs/rNN/        Scout: probes and its clone for round NN
pjl/cases/<scene>-RNN/
  base.diff                orchestrator: copy of pjl/current.diff at the start of the round
  case.md                  Investigator: claim and argument (headings in formats.md)
  explanation.html         Investigator: textbook derivation (from explanation_template.html)
  demo.diff                Investigator: demo correction on top of base.diff, changes only the bug
  evidence/key.mp4         Investigator: lead clip of the key moment, as is | corrected
  evidence/angles/*.mp4    Investigator: as is | corrected from every camera
  evidence/                Investigator: anything else (plots, measurements, videos)
  WITHDRAWN.md             Investigator, instead of a case: why
  BLOCKED.md               any role, only if blocked
  review.md                Judge, only if the explanation was sent back
  ruling.md                Judge
  card.html                pjl/card.py
  verdict.md               orchestrator: the human's reply, verbatim
  runs/                    clones, raw logs, run outputs (gitignored)
pjl/fixes/runs/upstream    Corrector: one upstream simulator clone, branch pjl/<fix-id> per fix, from the pinned commit
pjl/fixes/runs/engine      Corrector: upstream engine clone and build, only if an engine fix is tried
pjl/fixes/<scene>-FNN/     (NN = the round)
  fix.md                   Corrector (headings in formats.md)
  fix.diff                 Corrector: the fix on top of the case's base.diff (for $RUN --diff)
  send.diff                Corrector, only when the fix is in a companion repository: the patch to send; fix.diff stands in for it
  current.diff             Corrector: the new current version (copied to pjl/current.diff on approve)
  fix_review.md            Reviewer: F1–F5, outcome
  send_card.html           pjl/card.py --fix (the fix card)
  send_verdict.md          orchestrator: the human's SEND / HOLD reply, verbatim
  hold.md, held/NN/        pjl/hold.py: what the human wants changed, and the reviewed version it replaces
  evidence/                Corrector: videos and measurements with the real fix
  runs/                    Corrector: its clone and runs; runs/review/: the Reviewer's
```
Templates: `formats.md`, `explanation_template.html`.
