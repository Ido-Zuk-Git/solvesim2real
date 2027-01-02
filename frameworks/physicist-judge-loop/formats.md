# Formats

`pjl/card.py` parses `case.md` and `ruling.md`. Use exactly these headings: lower-case, single
word (letters, digits, `_`), `## ` level, in this order. Replace the `<...>` parts. In the
one-line fields (`id`, `simulator`, `scene`, `kind`, `claim`, `bug_location`, `bug`) the card
shows only the first non-empty line. Commands are written for the working directory, with the
scene commands `$RUN`, `$CLONE`, `$VIDEO`, `$UPSTREAM`, `$PY` set as `SCENE.md` `## commands` says.
`NN` is the round number (two digits); the case of round NN is `<scene>-RNN`, its fix `<scene>-FNN`
(fixed: the tools find cases and fixes by these patterns).
Numbers written "default N" below are defaults from `pjl/config.json`.

## Quick index
| Section | Written by | Key headings / contents |
|---|---|---|
| `## UPLIFT.md` | Uplift | `outcome`, `from`, `to`, `environment`, `scene_changes`, `model_changes`, `behaviour`, `differences`, `checks`, `baseline`, `carried_fixes`, `not_ported`, `commands` |
| `## SCENE.md` | Uplift | Scene description, `## log`, `## commands` |
| `## Scene commands` | Uplift | Contract for `$RUN`, `$CLONE`, `$VIDEO`, `$UPSTREAM`, `$PY` |
| `## sim/version.json` | Uplift | Pinned commit, engine, device, determinism, paths |
| `## candidates.md` | Scout | `Top:` line, `## Cnn` entries, `## Parked` |
| `## case.md` | Investigator | `id`, `simulator`, `scene`, `kind`, `claim`, `title` (optional), `bug_location`, `bug`, `parts`, `demo_correction`, `evidence`, `why_problem`, `why_reality`, `sources`, `strongest_objection`, `flips`, `alternatives`, `reproduce` |
| `## explanation.html` | Investigator | Sections `map`, `roadmap`, `see`, `physics`, `algorithm`, `gap`, `alternatives`, `fix`, `open`, `sources`; Figure 1, 3-level steps, 4 checks |
| `## verdict.md` | Orchestrator | `ACCEPT <id> \| BASE yes/no`, `REJECT <id>`, or `STOP` |
| `## review.md` | Judge (return) | Section-by-section defects in `explanation.html` |
| `## ruling.md` | Judge | `reran`, `explanation_check`, `sources_check`, `alternatives_tried`, `answers` (Q1–Q8), `flips`, `overall`, `deciding_reason`, `open_doubts` |
| `## fix.md` | Corrector | `case`, `level`, `patch`, `stand_in`, `upstream_status`, `tests`, `generality`, `cost`, `correctness`, `interactions`, `video`, `balance`, `pr_text`, `review_answers`, `hold_answers` |
| `## fix_review.md` | Reviewer | `answers` (F1–F5), `outcome`, `points`, `checks_run` |
| `## send_verdict.md` | Orchestrator | `SEND <fix-id>` or `HOLD <fix-id>: <reason>` |
| `## history.md entry` | Orchestrator | Per-round summary (`case`, `parts`, `outcome`, `reason`, `fix`, `send`) |
| `## lessons.md line` | Judge / Reviewer | One-line generalised rule with single role tag |

## UPLIFT.md (Uplift; workspace root, rewritten at each setup or uplift, a copy in `sim/uplift/<NEW>/`)

`## outcome` is exactly `passed` or `blocked` on its first line; the orchestrator reads it. `OLD`
and `NEW` are the first 12 hex of the previous and the new pinned commit (`OLD` is `none` at
initial setup: then `## from` and the `old` column of `## behaviour` say `none (initial setup)`,
`## scene_changes`, `## model_changes`, `## differences` and `## carried_fixes` each say
`none (initial setup)`, and there is no `$W/scene.diff`, `$W/seeds.csv`, `$W/compare.py` or
`$W/compare.csv`); `$W` is `sim/uplift/<NEW>`.

````markdown
# Uplift <scene>: <simulator> <OLD> -> <NEW>

## outcome
<passed | blocked>
<if blocked: one line, why>

## from
<simulator> <version> commit <sha> (<date>; on upstream <branch>: <yes | no: where it came from>), <engine> <version>, Python <version>, interpreter <path>

## to
<simulator> <version> commit <sha> (head of <repo> <branch>, fetched <date>; committed <date>), <engine> <version> (newest release <version>; pin `<spec>` in <file:LINE>), Python <version>
<commits between OLD and NEW: <n>, or "not comparable" (OLD not an ancestor); files changed in the code the scene uses, one line>

## environment
<interpreter path; commands that built it; requested requirements (and the file they come from) and exact versions ($W/freeze.txt or equivalent); each deviation (e.g. a headless build) and why>

## scene_changes
<"none", or one line per change: <file:LINE> | <what changed> | <why: the upstream change, with file or commit>>
Full diff: $W/scene.diff

## model_changes
<one line per difference in the compiled model or options that the scene exercises: <quantity> | <old> | <new> | <upstream source>; or "none found: <what was compared>">

## behaviour
| quantity | old | new | note |
|---|---|---|---|
| seeds that succeed (<the scene's success test: metric and threshold>) | <n>/<seeds> | <n>/<seeds> | <seeds that differ> |
| <success metric> at the end: min / median / max | <...> | <...> | |
| seed <s>, t = <S> s (<event>): <key quantities, with units> | <...> | <...> | |
| ... (the logged seeds x the scene's key moments) | | | |
| run time per seed, --no-log, median wall_s | <...> | <...> | |
Per seed: $W/seeds.csv. Trajectories: $W/compare.csv (from $W/compare.py).

## differences
- <every difference found between old and new behaviour, one line each, with its number and its cause, or "cause unknown">

## checks
| check | command | result |
|---|---|---|
| determinism: every seed twice | <...> | <n>/<n> identical state hashes; or not deterministic: where from, and the range of each metric over `repeats` runs |
| log does not change the run: seed <s> with and without the log | <...> | <same hash: yes/no> |
| a probe diff changes the hash: <parameter> in <file:LINE> | <...> | <hash changed: yes/no; --base none restores it: yes/no> |
| video: one run, two side by side, every camera | <...> | <files, duration, codec> |
| result record and log description complete | <...> | <missing fields, or "none"> |
| upstream not moved; engine version | <...> | <...> |

## baseline
`sim/baseline-<NEW>.json`: <n> seeds; seed <s>: <hash>.

## carried_fixes
<"none" (no pjl/current.diff), or one line per approved fix: <fix id> | <carried as is | adapted: how | dropped: already upstream in <commit>> | <its key measurement on the new current version>>

## not_ported
<what could not be ported and why, or "nothing">

## commands
```bash
<every command, in order, that reproduces this uplift from the workspace root>
```
````

## SCENE.md (Uplift; workspace root)

Describes the scene on the pinned version only (no history; that is in `UPLIFT.md`). Plain lines:
- what the scene is: the benchmark and case (from `SIMULATION.json`), the task, the robot or agent,
  the objects and their sizes and placement, gravity and other world settings;
- `Simulator:` <simulator> <version> at upstream commit <sha> (<commit date>), <engine> <version>,
  <language runtime and version>; pinned in `sim/version.json`, set up or uplifted <date> (`UPLIFT.md`);
- `Engine code:` <in the export (source in the simulator's repository: <path>) | a released binary package>;
- `Device:` <cpu | the GPU model and driver>; what the simulator cannot run on it (features, solver
  modes, with the error it gives), and how the benchmark's own device differs, if it does;
- `Determinism:` <bit-identical | not: where from, and the run-to-run range of the success metric over
  `repeats` runs (rule 10)>;
- `Scene check:` <per probe: what was changed, from and to, and the line flip.py printed>
- `Control:` <reacts to the state: what it reads and does | replays recorded commands, because ...>; variants, if any;
- control and timing (physics step, control rate), episodes (seeds, the fixed inputs, how an
  episode ends);
- files: the scene's code, its configuration, its fixed inputs, `sim/<simulator>/` (read-only),
  `sim/tools/` (the commands);
- the seeds (including the split into thirds and a reserve seed set or deterministic seed-generator
  command for Judge extensions), the success test (a `scene_metrics` value of the result record and
  its threshold) and the key quantities to compare over time;
- measured on this version: run time of a seed with and without log, which seeds succeed, the
  success metric (range);
- `## log`: where a run's log is, its description file, and how to load it with `$PY` (a few
  lines of code); the cameras `$VIDEO` knows, each in one line (what it frames);
- simulator-specific notes the later roles need (where the simulator keeps its global options,
  how to read contact or constraint data from the log, how to run the simulator's other
  environments for a generality survey, the working graphics/rendering backend and render device, the working
  `ffmpeg`/`ffprobe` paths or `$PJL_FFMPEG`, and how its tests and working style-tool commands run);
- `## commands`:

```bash
RUN="<command>"        # run one seed            (Scene commands, below)
CLONE="<command>"      # make a patched clone
VIDEO="<command>"      # render a video
UPSTREAM="<command>"   # has upstream moved?
PY="<interpreter>"     # the environment's interpreter, for your own scripts
```

## Scene commands (written by the Uplift; `SCENE.md` `## commands`)

The framework fixes what each command produces and how it is checked, not how it works. Every
command reads the pinned version from `sim/version.json` (or the file `$PJL_VERSION` names) and
fails with exit 7 if there is none; heavy ones (`RUN`, `VIDEO`) refuse to start with less than
`$PJL_MIN_FREE_MB` available (exit 6), take the machine-wide slot (rule 6) and run their
simulation under `pjl/capped.sh` with `$PJL_CAP_SIM` (killed by the cap: exit 137).
Keep `RUN=` a one-line string or executable path (`pjl/flip.py` reads it from `SCENE.md`); to stay
safe under `zsh` (where multi-word command variables, unquoted globs, and exported shell functions
fail), either point each variable at a single executable wrapper script in `sim/tools/` or note in
`SCENE.md` that multi-command scripts must run under `bash`, and use `command cp -f`,
`command mv -f`, and `/bin/rm` with exact paths so interactive shell aliases never hang unattended
roles (see `README.md`, "Shell note (macOS / zsh and aliases)").

**`$RUN --seed N --out DIR [--base B] [--diff F] [--no-log]`** (scene options, if any, listed in
`SCENE.md`). Runs seed N on the pinned commit with B applied, then F on top: B is a cumulative
diff against the pinned commit (default `pjl/current.diff`; `none`, or a missing or empty file,
means the pinned commit); F is a diff made against B in a clone from `$CLONE`. Both are applied to
an export of the pinned commit, never to the reference clone (a diff that does not apply: exit
4), and the run checks that the simulator it imports or starts is that export (exit 3 if not).
Writes `DIR/run.json` and prints it as one JSON line, with at least:
`seed`, `commit`, `base_sha256`, `diff_sha256` (null when absent), `export` (the path of the
patched export, for your own scripts), `engine`, `engine_version`, `device`, `state_hash` (sha256 over the
full simulated state at every step: equal runs give equal hashes when the scene is deterministic), `baseline_state_hash`,
`matches_baseline` (null without a baseline entry; when the scene is not deterministic: every scene
metric inside its baseline range), `scene_metrics` (`{name: scalar}`, including
the success metric), `wall_s` (wall time of the simulation process) and `peak_rss_mb` (its peak
resident memory), and `logs` (null with `--no-log`); optionally `steps`, the number of simulation steps in `wall_s` (`cost.py`
then refuses to compare two runs of different length). Unless `--no-log`, `DIR/log/` holds the full
state log, **self-describing**: a description file names every array, its shape, its units and its
column or element names (joints, bodies, contacts, ...), so that a reader never hard-codes a
dimension; plus whatever the video command needs to re-render the run (for example the model as
compiled for this run).

**`$CLONE DIR [--base B]`**: the only way to make your own copy of the simulator. A git clone of
`sim/<simulator>/` in DIR (which must not exist or be empty), detached at the pinned commit with
the tag `pjl-pinned`, B applied and committed with the tag `pjl-base`. Prints one JSON line
`{clone, pinned, base, base_sha256}`.

**`$VIDEO LOG [LOG2] --out x.mp4 [--cam C] [--t0 S] [--t1 S] [--slow K] [--labels A B]`** and
**`$VIDEO LOG [LOG2] --angles DIR [...]`**. LOG is a run directory (the `--out` of `$RUN`). One run,
or two side by side (left LOG, right LOG2) aligned on simulation time, each rendered from its own
log and model, so that the two may come from different bases and diffs. `--cam`: a camera named in
`SCENE.md` (default: the first); `--angles DIR`: every camera, `DIR/<cam>.mp4`. `--t0/--t1`: the
simulation-time window in seconds; `--slow 4` plays at quarter speed; labels stamped on each half;
the simulation time stamped on each frame. Output: H.264 (yuv420p) mp4.

**`$UPSTREAM`**: one JSON line `{repo, branch, pinned, upstream, moved}`; `moved` is true when the
upstream head is no longer the pinned commit, or — when `sim/version.json` lists `companions` —
when any companion repository's upstream head has moved past its pinned commit (include each
companion's status in the JSON when companions are configured).

**`$PY`**: the environment's interpreter (or runtime) with the simulator's dependencies, for your
own scripts; such a script imports or starts the simulator from the `export` of a `run.json`.

**Checks** (the Uplift runs them at each setup and uplift; `UPLIFT.md` `## checks`): every seed run
twice gives equal state hashes; the log does not change the state hash; a probe diff changes it and
`--base none` restores it; `$VIDEO` makes a playable mp4 from every camera, for one run and for two;
every field above is present; the baseline `sim/baseline-<c12>.json` holds each seed's hash. When
the simulator is not deterministic (rule 10), hashes are replaced by metrics: `repeats` runs per seed
give the baseline range, the log does not move a metric outside it, a probe diff moves one outside
it, and `--base none` brings it back inside.

## sim/version.json (Uplift)

```json
{"simulator": "<name>", "repo": "<upstream url>", "branch": "<default branch>", "commit": "<full sha>",
 "commit_date": "<ISO date>", "engine": "<engine name>", "engine_version": "<version>",
 "engine_in_export": <true: the engine is source in this repository, loaded from the export | false: a released binary package>,
 (when true, "engine_version" is the version of the released runtime or compiler the engine's source runs on, named in
  "engine_package"; the engine's own version is the pinned commit)
 "device": "<cpu | cuda:0 ...>", "deterministic": <true | false>,
 "python": "<the environment's interpreter, relative to the workspace or absolute>",
 "clone": "sim/<simulator>", "baseline": "sim/baseline-<c12>.json"}
```
When the scene also uses code or models of another repository (a benchmark that keeps its tasks, controllers or assets in
its own), that one is a **companion**, pinned like the simulator:
`"companions": [{"name": "<name>", "repo": "<upstream url>", "branch": "<default branch>", "commit": "<full sha>", "clone": "sim/<name>"}]`.
`$RUN` loads it at that commit and checks so, and `$UPSTREAM` reports `"moved": true` when any companion repository moves too. `--diff` patches the simulator only, so a cause in a companion is corrected in
the measurements by a stand-in (`fix.md`, `## stand_in`).
Further fields the commands need (an import name, a launcher) may be added; the commands document
them in their own help.

## candidates.md (rewritten each round; renamed `candidates.round-NN.md` at round end)

````markdown
# Candidates, round NN (version: pinned commit <first 12 hex> + <fix ids, or "no fixes">)

Top: C<nn> — <one line: why this one first>
(or) Top: none — <one line: why no candidate is worth a case>

## C01 <short title>
- claim: <one line, plain words>
- kind: <wrong modeling | absent physics | wrong parameter>; a merged candidate may list several, joined by " + "
- where: <path/to/file.py:LINE>; several separated by "; "
- parts: <"none" for a single suspicion; for a merged candidate, one line on why the parts belong together, then:>
  - P1 <one line> | <path/to/file.py:LINE> | <quick check of this part>
  - P2 <one line> | <path/to/file.py:LINE> | <quick check of this part>
- history: <"none", or the earlier round(s) or known finding (another run's id) that tried this, and what is new since>
- why_suspect: <why this looks wrong>
- quick_check: <what you measured or read, with the command or source>
- reference: <real-world source: URL and what was read there, or "estimate: <basis>">
- visible: <video | plot only | number only>
- how_to_test: <what the Investigator should do first>
- flips: <the line `flip.py` printed, with its command; or "not tested">
- rank: <1 = most promising; rank 1 is the Top candidate>

## Pushes
<the table `flip.py --push` printed, with its command, and per row what was changed, from and to; for each that flips results: `right`, `wrong (Cnn)` or `unknown`, with the source>

## Parked
- <suspected bug inside the engine's compiled code that cannot be probed through the simulator, one line, with where it was seen (only when `engine_in_export` is false)>
- <known: a finding of another run (`known_findings` in `SIMULATION.json`), or an open pull request of the simulator, already sent upstream, whose diff you read and found to correct the same cause, that acts in this scene: its id, its pull request, and what it does here>
````

## case.md

Short fields: numbers and pointers to evidence or sources, no essay text. A field marked
"≤ 3 lines" holds at most three lines.

````markdown
# <scene>-RNN

## id
<scene>-RNN

## simulator
<simulator> <version> (commit <sha>) + approved fixes <fix ids, or "none">, <engine> <version>

## scene
<scene name and what it does, one line>

## kind
<wrong modeling | absent physics | wrong parameter> (several joined by " + " for a merged case)

## claim
<ONE line, plain words, for the human>

## title
<Optional: a short title for the finding, when the candidate's no longer fits (a number or a cause that the case corrected). The
published record takes it instead of the candidate's.>

## bug_location
<path/to/file.py:LINE> (several separated by "; ")

## bug
<ONE line: what the code does wrong>

## parts
<"none" for a single suspicion; for a merged case one line per part:>
- P1 | <what the code does wrong, one line> | <path/to/file.py:LINE> | <kept | dropped: reason>

## demo_correction
<≤ 3 lines, plain words, shown on the card next to demo.diff: what it changes and where (path:LINE).
Only the bug: <why nothing else changes>. Only a demo: <what a real fix would still have to settle>.>

## evidence
- key.mp4 | video | both | Q1,Q2 | <what the key moment shows>
- <file name> | <video/plot/measurement/log/code/other> | <as-is/corrected/both/none> | <Q1,Q3> | <what it shows, with its number>

## why_problem
<≤ 3 lines: simulated value vs expected value, each with the command or evidence file.>

## why_reality
<≤ 3 lines: what the real hardware and materials do, each number with [S#].>

## sources
- S1 | <URL> | <what exactly was read: table, section, page> | <value used>
- S2 | <URL> | <...> | <...>

## strongest_objection
<≤ 3 lines: the best argument that this is not a bug; your answer, with a number.>

## flips
<the line `flip.py` printed; the command is in `## reproduce`>
<only when unused seeds were `unclear` and pooled with earlier seeds: pooled with <seeds>: <the line `flip.py` printed>>
<only when an open upstream pull request changes the result: with <URL> applied: <the line `flip.py` printed>>

## alternatives
- intended or documented behavior | <what we would see if true> | <test, number, evidence file or [S#]> | refuted
- an artifact of this scene's controller rather than the simulator | <...> | <...> | refuted
- the real system would do the same | <...> | <...> | refuted
- <other alternative> | <...> | <...> | <refuted / not refuted>

## reproduce
```bash
# RUN, VIDEO, PY: as in SCENE.md, ## commands
CASE=pjl/cases/<scene>-RNN
$RUN --seed <N> --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed <N> --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam <cam> --t0 <S> --t1 <S> --slow <K> --labels "as is" "corrected"
<commands that produce each other evidence file>
```
````

Every reproduce command takes its output path as an argument (`--out`, `--angles`, a script
argument), under `$CASE/runs/` or `$CASE/evidence/`, never a fixed path inside a script: the
Judge re-runs the commands with those paths redirected to `$CASE/runs/judge/`. Every script the block names lies in
`evidence/` (`runs/` is not published), runs under `$PY` when it imports anything but the standard library (`python3` does not
have the simulator's packages), and has no name of a standard Python module (`copy.py`, `statistics.py`: another script's
`import` would find it). `python3 pjl/reproduce.py $CASE` checks all this. Write `## reproduce`
commands so they run cleanly in `bash` and bypass interactive shell aliases with `command cp -f`,
`command mv -f`, and `/bin/rm` with exact paths (see `README.md`, "Shell note (macOS / zsh and aliases)").

Evidence lines: one per file, five fields separated by `|` (no `|` inside a field); the file
name is relative to `evidence/`. A listed file that does not exist is flagged "missing" on the
card. `key.mp4` and `angles/*.mp4` are shown on the card from their fixed paths; the angle
videos need not be listed, and `export.py` does not publish them (unless `explanation.html` shows
one). Question tags in the fourth field refer to the Judge's eight questions
(`judge.md`, step 5): `Q1` unreal problem evidence; `Q2` correction closer to reality; `Q3` causal
link (demo changes only the bug); `Q4` bug predicts problem read alone (bonus); `Q5` plausible
sim2real gap and convincing argument; `Q6` documented/intended or scene setting; `Q7` plausible
alternatives refuted; `Q8` correcting it flips the overall result. Alternative lines: four fields separated by `|`; at least three,
always including the three above. A case has every alternative refuted (else `WITHDRAWN.md`).
Source lines: four fields separated by `|`. Every real-world number in the case cites an `S#`;
a number with no source is written `estimate: <value>, <basis>`.

## explanation.html

The page that explains the case to a human who is not an expert. Copy `pjl/explanation_template.html`: it is a complete
worked example of these rules, from a real case. Two more worked examples show other kinds of claim:
`pjl/examples/explanations/incline.html` (geometry and friction: a block on an incline) and
`pjl/examples/explanations/spring_euler.html` (an algorithm: explicit Euler adds energy to a mass on a spring). Open the
one closest to your case; copy their structure, not their physics.

### The reader
A first-year physics, computer-science or mathematics student, or an engineer from another field. They know: Newton's
laws, vectors and their components, torque, derivatives, units, reading code. They do not know: the simulator, the
physics engine, contact solvers, controllers, robotics terms, this codebase. Anything beyond the first list is taught
on the page, in a Background expander (Level 2 below), before it is used. The test of the page: such a reader, reading
only what is always visible, can say in their own words what was observed, why it is wrong, what causes it and what
fixes it, and can check every step if they open the expanders.

### Page order
Sections in this order, with these ids (a `<section id="...">` each):

| id | content |
|---|---|
| (top) | Title: the claim as one plain sentence. Lede: at most three sentences: what is observed, why it is wrong, what fixes it, one number each. |
| `map` | **Figure 1, the scene map** (rules below), and under it the notation table. |
| `roadmap` | The argument in 4–6 numbered steps, drawn as a small flow diagram (boxes and arrows, no prose paragraphs). Each step is one plain sentence and names the section that proves it. |
| `see` | What is observed. It opens with **the key video** (rules below), so the reader sees the behaviour before any number; then a plot of the logged data, with the measured numbers. |
| `physics` | What the real system does, derived from first principles and sources. |
| `algorithm` | What the simulator computes instead: the code path or model as coded, with its own schematic. |
| `gap` | The two side by side: why the simulator's result differs from reality, with this scene's numbers. |
| `alternatives` | One table row per other explanation: alternative / what we would see if it were true / test / result. |
| `fix` | What the demo correction changes, why it closes the gap, the number before and after. |
| `open` | What remains open (a table). |
| `sources` | `[S#]` sources (same numbers as `## sources` in `case.md`) and `[E#]` evidence files. |

### Figure 1, the scene map
One figure, at the top, that shows the whole physical scene and is the index of every symbol on the page.
- The bodies, drawn to scale from logged numbers (the caption states the scale), with their names; the world axes and
  every body or joint frame the page uses, each axis with its positive direction.
- Every force, torque, velocity and other vector the page uses, as an arrow with its symbol and its value in this scene,
  labelled next to its head. Every angle and signed quantity with its positive sense drawn.
- Every length and angle the page uses, as a dimension line or arc with its symbol.
- Every parameter attached where it acts: a coefficient at its contact or element, a mass at the centre of mass, an
  inertia or armature at its body or joint, a gain at the actuator it drives, a time step on a clock badge.
- Quantities that are measured (read from the logs of a run, of the simulator or of the real system) are marked with
  the measured marker `◉` (class `meas`), so the reader sees what was observed and what is derived.
- One colour code on the whole page, from the CSS variables: forces and torques `--force`, motion `--motion`,
  geometry `--muted`, parameters `--param`, reference or ideal values `--ref`. A legend in the figure or its caption.
- Insets are allowed inside the figure, labelled (a), (b), (c): a zoom on a contact, a side view, a joint. A crowded
  map is split into insets, not into a second scene figure.
- Under the figure, the notation table: symbol | meaning | unit | value in this scene | where in Figure 1 (inset, or
  "eq. (n)" for a symbol defined by an equation) | source (`[S#]`, `[E#]`, or "eq. (n)").

**Nothing exists that is not on the map.** Every symbol used anywhere on the page (equations, plot axes, tables,
captions, sentences) appears in Figure 1 with exactly the same spelling and subscripts, or is defined by a numbered
equation from symbols that do. The one exception: a local symbol used only inside one expander (an integration
variable, a dummy index, a helper in one proof) is defined where it is used and goes on neither. A quantity that lives inside the solver or controller (a solver parameter, an internal
force, a gain) is still placed on the map where it acts; a scalar of the solver that acts nowhere in space goes in a
small labelled panel beside the inset of the place it belongs to (for example "solver values of one contact"). The
`algorithm` section adds its own schematic of how such quantities are computed. Verbatim quotations of sources and
the source list are not covered by this rule. The notation table, Figure 1, the equations and the plots agree exactly.

### The derivation step
Every derivation on the page (in `physics`, `algorithm`, `gap`, `fix`) is a chain of steps. One step is one claim and
one numbered display (a pair of equations that belong together, such as the two lines of an update rule, may share a
number):

```html
<div class="step" id="s3">
  <p class="claim">Step 3. The block should stay at rest: the friction it needs is below the limit.</p>
  <div class="eq"><math display="block">…</math><span class="n">(3)</span>
    <span class="why">Coulomb's law of static friction [S2], at the contact of Figure 1(b); F<sub>t</sub> from (2), F<sub>n</sub> from (1).</span>
    <span class="dir">Assumed: the block is at rest. Required: (3). The converse is false: (3) alone does not prove that it is at rest.</span>
    <span class="num">Here: 2.45 N ≤ 0.60 × 4.25 N = 2.55 N. Units: N ≤ N.</span>
  </div>
  <details class="steps"><summary>Show every step</summary> … </details>
  <details class="bg"><summary>Background: static and kinetic friction</summary> … </details>
</div>
```

Three levels:
- **Level 0, always visible: the argument.** The claim line (plain words), the equation with its number, and three
  lines under it:
  - `why`: where it comes from: the law used (with `[S#]` if from a source), the numbered equations it combines, or
    the figure it is read from. "The geometry gives", "it follows that" or "by definition" never stand alone.
  - `dir`: the logical direction: what is assumed, what is required, what follows; where the converse is false, say so.
    Omit only for a pure definition, and then the `why` line says "definition".
  - `num`: the equation with this scene's numbers put in, and the units checked. Omit only where no number applies.
  Reading only Level 0 must give the whole argument: no step of the logic may live only inside an expander.
- **Level 1, `<details class="steps">` "Show every step": the check.** The full algebra from the previous equations
  to this one, one operation per line (substitute, expand, cancel, take a limit, read off a figure), each line with
  its reason in a few words. A reader who opens it can check the step with pen and paper and nothing else.
- **Level 2, `<details class="bg">` "Background: …": the lesson.** Only where the step uses an idea beyond the first
  list of "The reader" (for example a friction cone, a constraint solver, a controller's gain, a joint-space inertia
  matrix). A short first-year lesson, with its own small figure where it helps, built from what the reader knows. Each
  idea gets one Background, at its first use (under the step, or under the figure where the idea first appears); later
  steps link to it.

Geometry is read from a figure. Where a step uses geometry (components, distances, angles, areas, paths), a figure
shows the construction itself: the triangle or path, the right angles marked, the angle marked where it is used, each
length labelled with the symbol in the equation, so the equation can be checked from the figure alone. Use an inset of
Figure 1 or a separate construction figure next to the step.

### Displays and prose
- The page is led by displays (figures, diagrams, equations, tables, code listings, animations; a step counts as one);
  prose connects them. Each section except `sources` opens with a display.
- Level 0 text: at most three sentences of prose between two displays; at most about `explanation_prose_words`
  (default 1000) words of running prose in total (fewer is better when the argument is complete). Claim lines, `why`/`dir`/`num` lines, captions, tables and everything inside
  `<details>` are not counted; the lede counts, the roadmap figure does not. A bulleted list is prose: each item counts as at least one sentence. Put lists of open
  points or alternatives in a table.
- Inside `<details>` there is no word limit, but the same standard: complete, plain sentences, every symbol on the map.
- Numbering: number joints, bodies, contacts and steps from 1 on the page; where the code counts from 0, say so once in
  the notation table (for example "joint i is the code's index i − 1").
- Language: formal, plain, complete sentences; no lab-notebook jargon or shorthand; a technical term is explained at
  its first use (or in a Background). No file names, paths or commands in running prose: they go in captions and in
  `sources`.

### Figures and animations
- **The key video** opens `see`: `evidence/key.mp4` (the as-is and corrected runs side by side, the same as on the
  card), embedded as `<figure><video src="evidence/key.mp4" poster="evidence/key_poster.png" controls muted loop
  playsinline preload="metadata"></video><figcaption>…</figcaption></figure>`. The poster is the video's frame at
  the key moment (`ffmpeg -ss <seconds into the video> -i evidence/key.mp4 -frames:v 1 evidence/key_poster.png`), so
  the page shows that moment before it is played, in screenshots and in print; the caption says which run time it is. The caption says, in plain words: which side is as is and which is
  corrected, the camera, the time span of the run it shows and the playback speed (for example "real time" or "4×
  slower"), what to watch and when (the moment where the two differ, with its time in the video and in the run), and
  the number that measures it (`[E#]`). A reader who watches it should know what the rest of the page explains. An
  illustrative example with no run (the worked examples in `pjl/examples/explanations/`) has no video.
- Diagrams must be clear: no overlapping labels or arrows; every arrow labelled next to its head; legible at 400 px
  width (there a figure is about 370 px wide, so SVG text of size ≥ W/32 user units, W the viewBox width, shows at
  ≥ 11 px: 15 units for W = 480, 20 for W = 640; inside an expander a figure is narrower, use ≥ W/28; in practice
  W = 480 suits most figures) and in dark mode (colours from the CSS variables; a plot image needs a transparent or dark-aware background);
  one idea per figure (Figure 1 is the one exception: it is the map, with insets); the positive sense of every axis,
  angle and signed quantity drawn, so the sign of each term can be read from the figure.
- Equations at phone width: an equation wider than about 360 px is broken into rows (at an "=" or a "+"), so
  that its `why`/`dir`/`num` lines never scroll out of view; put space (`<mspace width="0.2em"/>`) around
  function names (sin, cos, tan) in MathML; write a case distinction as rows, not with a stretched brace. A wide
  table or listing scrolls inside its own `.scroll` box, never the page.
- Inline SVG preferred; draw arrowheads as paths (no `<marker>`, no `url(#id)` or `<use>` references). To scale from
  logged numbers where practical; the caption states the scale.
- A quantity that is not a geometric object (time, a coefficient, an inertia, a rate, a gain) is attached to the
  figure where it acts or applies (time on the plot axis or the animation's clock).
- Animations only where a still figure cannot show the point (a mechanism evolving in time, measured quantities drawn
  onto a diagram): SVG `<animate>`/`<animateTransform>` or CSS keyframes with values sampled from the logs, or a short
  mp4 rendered from logged data (at most `video_max_mb`) as `<video src="evidence/<file>.mp4" controls muted loop
  playsinline>`. The caption states the playback speed and the data source. Never decoration.

### Content
- Derive from first principles why the observed behaviour is wrong and what the fix could be, with a worked number from
  this scene at each step; one table row per alternative with the figure or number that refutes it; what remains open.
- Citations: figures, equations and table rows that use a real-world number cite it `[S#]`; evidence is cited `[E#]`.
  A number computed only for this page (a recomputation from the logs, a figure's data) is evidence too: save the
  script and its output in `evidence/` and cite them `[E#]`.
- Self-contained: inline CSS, no scripts (`<details>` needs none), no external fonts or network; images and videos as
  relative paths into `evidence/` (the card inlines them).

### Checks before finishing (the Investigator; the Judge repeats the first three)
1. **Look at the page.** Render with `pjl/render.py` (light, `--dark`, `--phone`; animations with `--at` at several
   times; `--select` for each figure; a separate `--out` folder per render, which clears it first), open the PNGs and fix every overlap, clipped label, broken glyph, unreadable
   diagram and missing image. Judge the page from the images, not from the source. `render.py` shows the page as
   loaded, with every `<details>` closed; add `--open-details` to see their content.
2. **Walk the symbols.** Go through the page symbol by symbol (equations, axes, tables, captions, sentences, expanders)
   and find each in Figure 1 or in a numbered equation; check the notation table against both.
3. **Read Level 0 cold.** Read the page with every expander closed, as the reader of "The reader": for every symbol,
   sign and step ask "where is this drawn or defined, and why does it follow?". Fix every answer that lives only in an
   expander, the logs, the code or your own head.
4. **First-year reader test.** `python3 pjl/reader.py <casedir>` (see `reader.md`) gives the page to a separate, small
   model that plays the reader and writes `<casedir>/runs/reader/reader-NN.md`: the argument retold in its own words,
   and every place where it got lost. **Its report is a one-sided test.** Every place where it got lost, and every
   point its retelling gets wrong, is a signal: fix the page, or, if the page is right and the reader misread it, make
   that passage harder to misread. A report with no problems proves nothing: it does not show the page is clear, and
   it is never cited as evidence of clarity. Its reports vary a lot from run to run (different items, different counts on the same page):
   treat each item on its merits, and an item that recurs in two runs as a strong signal. Run it after the page is
   finished and again after each round of fixes, at most three times before the Judge's review, plus once on a return; each run takes a few minutes.
   When you fix an item, search the page for every other place with the same wording or number (title, lede,
   roadmap, steps, captions, closing lines) and fix those too; when a caption describes a plot, check it against how
   the plot is actually drawn. Answer
   every item in `<casedir>/runs/reader/response.md`: `<item> | fixed: <what changed> | or kept: <why the page is right
   and what was changed so it is harder to misread>`.

## verdict.md (orchestrator: the human's reply to the card, verbatim)

The card shows the case and the section "Proposed correction (used for the 'corrected' video)":
`demo.diff` in full and `## demo_correction`. The reply is exactly one line, one of:

```
ACCEPT <id> | BASE yes
ACCEPT <id> | BASE yes: <reason>
ACCEPT <id> | BASE no: <reason>
REJECT <id>: <reason>
STOP
```
`<id>` is the case id. `ACCEPT`: the bug is real; the Corrector runs. `BASE yes`: the demo
correction is the accepted starting point for the Corrector (still to be made general and
measured); an optional one-line `: <reason>` gives the Judge a grounded basis for its lesson (and
is stripped before export, like every other human free-text reason). `BASE no: <reason>`: the
Corrector must not build on it and designs from the cause, taking the reason into account.
`REJECT`: not accepted; the round ends. `STOP`: the loop stops.

The orchestrator may add a line `date: YYYY-MM-DD` (the day of the reply); without it, the export
uses the day the file was last written. Only the verdict line and that date are published
(`pjl/export.py`); any other text in the file stays in the workspace.

## review.md (Judge, only when the explanation fails its check)

```markdown
# Review <scene>-RNN
- <section id, or `case.md ## <field>`: a gap in the case or its alternatives counts too> | <what fails: diagram, equation, number, source, text limit or standard> | <what is right or required>
```

## ruling.md

`card.py` reads only the `## answers` rows that start with `| Q1 |` … `| Q8 |` and have `yes`,
`no` or `unclear` in the second column; the rest of the row is the reason (no `|` inside it).
`## overall` must be exactly `bug` or `not a bug` on its first line. `## explanation_check`
starts with `correct` or `errors found` on its first line.

````markdown
# Ruling <scene>-RNN

## reran
<What you re-ran (commands) and whether results matched case.md.>

## explanation_check
<correct | errors found>
returned to the Investigator: <no | yes>
- <each remaining error: section id, what is wrong, what is right>
- minor: <section id> | <a small display defect that misleads nobody> | <what is right> (the Corrector puts it right)

## sources_check
- S1 | <confirmed | not confirmed: what the source actually says | not opened: why>

## alternatives_tried
- <alternative you raised yourself> | <test, with command or file> | <refuted / not refuted>

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | <yes/no/unclear> | <one line> |
| Q2 | <yes/no/unclear> | <one line> |
| Q3 | <yes/no/unclear> | <one line> |
| Q4 | <yes/no/unclear> | <one line> |
| Q5 | <yes/no/unclear> | <one line> |
| Q6 | <yes/no/unclear> | <one line> |
| Q7 | <yes/no/unclear> | <one line> |
| Q8 | <yes/no/unclear> | <one line> |

## flips
<the line `flip.py` printed in the Judge's own test, on seeds or variants the case did not use>
<only when extended with extra unused seeds: extension (<seeds>): <the line `flip.py` printed>; pooled (<all Judge seeds>): <pooled verdict and counts>>
<only when an open upstream pull request changes the result: with <URL> applied: <the line `flip.py` printed>>

## overall
<bug | not a bug>

## deciding_reason
<One or two lines.>

## open_doubts
<What you could not settle, or "none".>
````

## fix.md

````markdown
# Fix <scene>-FNN

## case
<Case id; its kept parts, one line each. The human's base decision: BASE yes | BASE no: <reason>, and how it was used.>

## level
<The cause, and where it lives. One line per level: engine | simulator core | model defaults | special case:
the design alternative, feasible and acceptable or not, why chosen or not (evidence, cited docs). For an engine
level that was tried and not finished: what was tried (commands, how far) and why it stopped.>

## patch
Branch `pjl/<scene>-FNN` in `pjl/fixes/runs/upstream` (and/or the engine clone `pjl/fixes/runs/engine`), commit <sha>, based on <the pinned commit <sha> | the upstream head <sha> (moved since the pin; rebased) | branch pjl/<earlier fix id>, because ...>.
```diff
<the patch>
```
<If the fix is in the engine: what fix.diff holds instead (the simulator-side stand-in, or "empty").>
<If the fix is in a companion repository (sim/version.json): the branch is in `pjl/fixes/runs/<companion>`, based on that
repository's commit; the patch above is `send.diff`, what the pull request changes.>

## stand_in
<Only when `send.diff` exists: how fix.diff gives the scene the same behaviour as send.diff, and the evidence that the two are
equivalent: the compiled models compared value by value, equal state hashes over the seeds of the case, and every path on
which the two could differ (a model that is saved and restored, a reset, another robot or asset), with commands.>

## upstream_status
<Upstream head at fix time (commit <sha>): the pinned commit, or what changed since in the files of each part and whether the part is still there. Related issues/PRs with links, or "none found" and what you searched.>
- open PR <URL> | <the files both change> | <merges cleanly | conflicts in ...> | <the new tests of both on the merged code: pass | which fail | not needed: why>

## tests
<The `suite.py` command and its line: counts before and after, every changed test; any new test.>

## generality
<Where the bug's situation occurs across the simulator (environments, robots or agents, objects, model files), how it was
found (commands), and for each: covered by the fix or not, with evidence. What the fix does where the situation
does not occur. For a parameter fix: the condition that applies it, where it is true and false, and bit-identical
trajectories where it is false.>

## cost
<The `cost.py` command, its line, and its table (`evidence/cost.md`), with where the bug occurs and does not occur; what stayed `open`. Where there is a cost: why it is needed and why it is as small as it can be.>

## correctness
<The key measurement with the fix; the physics of the change; side effects checked (quantities, environments),
with commands and numbers; any new behaviour and why it is real.>

## interactions
<Fixes already approved (ids). Code they share with this fix. With the new current version: this case's key
measurement and each earlier approved case's key measurement, with commands and numbers.>

## video
<Paths in evidence/ and the commands that made them.>

## balance
<What was traded between simplicity and generality, plainly. Each knob, flag, gate or extra code path and its
measured need, or "none".>

## pr_text
<Title on the first line, then the body, in upstream's style. It gives the counts and directions of every flip test: the case's and the Judge's.>

## review_answers
<Only after a return: one line per point of fix_review.md: <n> | <what you did> | <evidence: file, command or section>>

## hold_answers
<Only after a HOLD that asked for a change (hold.md): one line per thing asked: <in your words> | <what you did, or why not> | <evidence>>
````

## fix_review.md (Reviewer)

`## outcome` is exactly `approve`, `return` or `reject` on its first line; the orchestrator reads
it. Answer rows start with `| F1 |` … `| F5 |` and have `yes` or `no` in the second column (no `|`
inside a field). `## points` is present only when the fix was returned; on the final ruling the
file is rewritten in full and each point keeps its line with its status.

````markdown
# Fix review <scene>-FNN

## answers
| F | answer | reason | evidence |
|---|---|---|---|
| F1 | <yes/no> | <one line: general?> | <your file, command, or fix.md section you confirmed> |
| F2 | <yes/no> | <one line: cost?> | <...> |
| F3 | <yes/no> | <one line: fundamental level?> | <...> |
| F4 | <yes/no> | <one line: correct?> | <...> |
| F5 | <yes/no> | <one line: balance?> | <...> |

## outcome
<approve | return | reject>
returned before: <no | yes>

## points
1. <what must change or be shown> | <open | answered | not answered>
2. <...> | <...>

## remarks
<For the human, none of them blocking: what you would tell them before they reply SEND, or "none".>

## checks_run
```bash
<every command you ran, in order, each followed by a comment with its result in one line>
```
````

## send_verdict.md (orchestrator: the human's reply to the fix card, verbatim)

After the Reviewer approves, the orchestrator builds the fix card (`python3 pjl/card.py --fix
pjl/fixes/<fix-id>` -> `send_card.html`: the before/after video made with the fix, the case's
explanation, `fix.diff` (or `send.diff` with its stand-in), the Reviewer's F1-F5, the measured line of `evidence/cost.md`,
`## cost`, `## level` and `## pr_text` of `fix.md`)
and shows it to the human. The reply is one line, written verbatim to
`pjl/fixes/<fix-id>/send_verdict.md`:

```
SEND <fix-id>
HOLD <fix-id>: <reason>
```
`SEND`: the human verified the finding and this correction and allows the upstream PR. It is then
opened by the human, or by the orchestrator only on the human's explicit instruction, from the
human's account. `HOLD`: not sent; the reason is kept. When the reason names something to change, `python3 pjl/hold.py --fix
<fix-id>` moves the review and this file to `held/NN/` and writes the reason to `hold.md` (`## change`); the changed fix is
reviewed again and gets its own reply, so this file starts anew. A later decision is appended as a new line
(the last line counts). Without a `SEND` line, no upstream PR may be opened and none may be
recorded (SolveSim2Real's validator refuses it). This is the human verification of the correction
in the SolveSim2Real framework contract; `verdict.md` (ACCEPT) is the verification of the finding.
As in `verdict.md`, a `date: YYYY-MM-DD` line may give the day; only the `SEND`/`HOLD` lines and
the date are published.

## framework_feedback (every role, last line of the final message)

Every role ends its final message with one line
`framework_feedback: <what in the pjl/ instructions or tools slowed you down or was wrong; none if nothing>`,
in general terms (no case data). `pjl/improve.py` collects these lines at the end of the run.

## improvement.md (orchestrator, at the end of a run: pjl/improve.py)

Written by `python3 pjl/improve.py`: the generalised lessons of `lessons.md` (case and fix ids
removed), the roles' `framework_feedback` lines, the first line of every `BLOCKED.md`, and the user's
own suggestions (asked at the end), plus a `## Proposed changes` section for the user to edit. It is the
text of a GitHub issue at SolveSim2Real: general rules and defects only, no case data, paths or names.
Nothing is sent without the user's go-ahead; `--recheck` cleans the edited text right before that.

## history.md entry (orchestrator, one per round, append only)

```markdown
## RNN <candidate short title>
- case: <scene>-RNN (C<nn> of candidates.round-NN.md)
- parts: <none | P1 <one line>; P2 <one line>>
- outcome: <accepted | rejected by the human | not a bug (Judge) | minor: real, flips no result (Judge or Investigator) | withdrawn (Investigator) | blocked (<role>)>
- reason: <verbatim: the human's reason ("none given" if none), the Judge's deciding_reason, or the first line of WITHDRAWN.md / BLOCKED.md; "-" if accepted>
- fix: <scene>-FNN approved | <scene>-FNN rejected by the Reviewer: <the first `no` row's reason> | <scene>-FNN blocked (<role>) | none
- send: SEND | HOLD: <reason, verbatim> | HOLD: <reason, verbatim>, changed, then SEND | not asked (no approved fix)
```

## lessons.md line

```
- <generalized rule, may name a question> | <scout/investigator/judge/corrector/reviewer> | <accept/reject/approve> | <case id or fix id>
```
The Judge writes one per human verdict (`accept`/`reject`, case id); the Reviewer writes at most one
per fix review (`approve`/`reject`, fix id), with role `corrector` or `reviewer`.
Use a single role tag: when a lesson spans more than one role, tag the primary role (the one that
acts first in the loop and can prevent the mistake earliest; every role reads `pjl/lessons.md`).
Struck-through (contradicted by a later verdict):
`- ~~<old rule> | judge | accept | <scene>-R01~~ (contradicted by <scene>-R03)`
