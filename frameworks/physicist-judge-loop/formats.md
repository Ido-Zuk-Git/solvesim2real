# Formats

`pjl/card.py` parses `case.md` and `ruling.md`. Use exactly these headings: lower-case, single
word (letters, digits, `_`), `## ` level, in this order. Replace the `<...>` parts. In the
one-line fields (`id`, `simulator`, `scene`, `kind`, `claim`, `bug_location`, `bug`) the card
shows only the first non-empty line. Commands are written for the working directory, with the
scene commands `$RUN`, `$CLONE`, `$VIDEO`, `$UPSTREAM`, `$PY` set as `SCENE.md` `## commands` says.
`NN` is the round number (two digits); the case of round NN is `<scene>-RNN`, its fix `<scene>-FNN`
(fixed: the tools find cases and fixes by these patterns).
Numbers written "default N" below are defaults from `pjl/config.json`.

## UPLIFT.md (Uplift; workspace root, rewritten at each setup or uplift, a copy in `sim/uplift/<NEW>/`)

`## outcome` is exactly `passed` or `blocked` on its first line; the orchestrator reads it. `OLD`
and `NEW` are the first 12 hex of the previous and the new pinned commit (`OLD` is `none` at
setup; then `## from`, `## behaviour` old columns and `## carried_fixes` say "setup"); `$W` is
`sim/uplift/<NEW>`.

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
| determinism: every seed twice | <...> | <n>/<n> identical state hashes |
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
- control and timing (physics step, control rate), episodes (seeds, the fixed inputs, how an
  episode ends);
- files: the scene's code, its configuration, its fixed inputs, `sim/<simulator>/` (read-only),
  `sim/tools/` (the commands);
- the seeds, the success test (a `scene_metrics` value of the result record and its threshold) and
  the key quantities to compare over time;
- measured on this version: run time of a seed with and without log, which seeds succeed, the
  success metric (range);
- `## log`: where a run's log is, its description file, and how to load it with `$PY` (a few
  lines of code); the cameras `$VIDEO` knows, each in one line (what it frames);
- simulator-specific notes the later roles need (where the simulator keeps its global options,
  how to read contact or constraint data from the log, how to run the simulator's other
  environments for a generality survey, how its tests and style tools run);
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

**`$RUN --seed N --out DIR [--base B] [--diff F] [--no-log]`** (scene options, if any, listed in
`SCENE.md`). Runs seed N on the pinned commit with B applied, then F on top: B is a cumulative
diff against the pinned commit (default `pjl/current.diff`; `none`, or a missing or empty file,
means the pinned commit); F is a diff made against B in a clone from `$CLONE`. Both are applied to
an export of the pinned commit, never to the reference clone (a diff that does not apply: exit
4), and the run checks that the simulator it imports or starts is that export (exit 3 if not).
Writes `DIR/run.json` and prints it as one JSON line, with at least:
`seed`, `commit`, `base_sha256`, `diff_sha256` (null when absent), `export` (the path of the
patched export, for your own scripts), `engine`, `engine_version`, `state_hash` (sha256 over the
full simulated state at every step: equal runs give equal hashes), `baseline_state_hash`,
`matches_baseline` (null without a baseline entry), `scene_metrics` (`{name: scalar}`, including
the success metric), `wall_s` (wall time of the simulation process) and `peak_rss_mb` (its peak
resident memory), and `logs` (null with `--no-log`). Unless `--no-log`, `DIR/log/` holds the full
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
upstream head is no longer the pinned commit.

**`$PY`**: the environment's interpreter (or runtime) with the simulator's dependencies, for your
own scripts; such a script imports or starts the simulator from the `export` of a `run.json`.

**Checks** (the Uplift runs them at each setup and uplift; `UPLIFT.md` `## checks`): every seed run
twice gives equal state hashes; the log does not change the state hash; a probe diff changes it and
`--base none` restores it; `$VIDEO` makes a playable mp4 from every camera, for one run and for two;
every field above is present; the baseline `sim/baseline-<c12>.json` holds each seed's hash.

## sim/version.json (Uplift)

```json
{"simulator": "<name>", "repo": "<upstream url>", "branch": "<default branch>", "commit": "<full sha>",
 "commit_date": "<ISO date>", "engine": "<engine name>", "engine_version": "<version>",
 "python": "<the environment's interpreter, relative to the workspace or absolute>",
 "clone": "sim/<simulator>", "baseline": "sim/baseline-<c12>.json"}
```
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
- history: <"none", or the earlier round(s) that tried this, and what is new since>
- why_suspect: <why this looks wrong>
- quick_check: <what you measured or read, with the command or source>
- reference: <real-world source: URL and what was read there, or "estimate: <basis>">
- visible: <video | plot only | number only>
- how_to_test: <what the Investigator should do first>
- rank: <1 = most promising; rank 1 is the Top candidate>

## Parked
- <suspected bug inside the engine's compiled code that cannot be probed through the simulator, one line, with where it was seen>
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

## alternatives
- intended or documented behavior | <what we would see if true> | <test, number, evidence file or [S#]> | refuted
- an artifact of this scene/controller/recording rather than the simulator | <...> | <...> | refuted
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
Judge re-runs the commands with those paths redirected to `$CASE/runs/judge/`.

Evidence lines: one per file, five fields separated by `|` (no `|` inside a field); the file
name is relative to `evidence/`. A listed file that does not exist is flagged "missing" on the
card. `key.mp4` and `angles/*.mp4` are shown on the card from their fixed paths; the angle
videos need not be listed. Alternative lines: four fields separated by `|`; at least three,
always including the three above. A case has every alternative refuted (else `WITHDRAWN.md`).
Source lines: four fields separated by `|`. Every real-world number in the case cites an `S#`;
a number with no source is written `estimate: <value>, <basis>`.

## explanation.html

A page from a good textbook: led by equations, figures, diagrams and animations; prose only
connects them. Copy `pjl/explanation_template.html`; it is a worked placeholder of these rules.
- Sections, in this order, with these ids: `symbols` (notation table), `see`, `physics`,
  `algorithm`, `gap`, `alternatives`, `fix`, `open`, `sources`.
- Text limit: each section opens with a display (figure, diagram, equation, table, code listing,
  animation); at most three sentences of prose between two displays; about 600 words of
  running prose in total (default `explanation_prose_words`; captions and tables not counted). A bulleted list is prose, not a
  display: every item counts as at least one sentence. Put lists of open points or alternatives
  in a table.
- Language: formal and clear, complete sentences, no lab-notebook jargon or shorthand. No file
  names, paths or commands in running prose; they go in captions and in `sources`.
- Notation: every symbol in the `symbols` table, with meaning, unit and value in this scene,
  before its first use. The same symbols in diagrams, equations and plot axes.
- Nothing undefined: every symbol used anywhere on the page (equations, plot axes, tables,
  captions, sentences) either appears in a diagram with exactly the same spelling and subscripts,
  or is defined by an explicit numbered relation to symbols that do (for example a per-contact
  quantity written with index i and the diagram labelled to match, or a stated equality with the
  measured values that justify it). A quantity that does not live in the main diagram (for
  instance an internal quantity of a solver or controller) gets its own small schematic showing
  where each acts. The notation table, diagrams, equations and plots agree exactly. The
  Investigator finishes by walking the page symbol by symbol against the diagrams.
- Equations numbered (1), (2), …; each follows from the one before or from a named law or
  definition. MathML (preferred) or plain HTML (`<sub>`, `<sup>`, Unicode).
- Every derivation is explained. Each equation has directly under it one line (`<span class="why">` inside its
  `.eq`; part of the display, not counted as prose) saying where it comes from: the law used (with `[S#]` if it is from a
  source), or the numbered equations it combines, or the figure it is read from. "The geometry gives" and "it follows
  that" never stand as the only reason. The logical direction is explicit: what is assumed, what is required, what
  follows, and where the converse is false. Example of the standard (from a rigid-body case): "held still means zero
  angular velocity at all times, hence zero angular acceleration, hence the moments balance; the converse is false,
  since a constant-rate turn also balances the moments."
- Geometry is read from the diagram. Where an equation uses geometry (components, distances, angles, areas, paths), a
  figure shows the construction itself: the triangle or path, the right angles marked, the angle marked where it is
  used, each length labelled with the symbol in the equation, so that the equation can be verified from the figure
  alone. If the main diagram would get crowded, add a separate construction figure.
- Diagrams must be clear: no overlapping labels or arrows; every arrow labelled next to its head; legible at 400 px
  width and in dark mode (colours from the CSS variables; a plot image needs a transparent or dark-aware background);
  one idea per figure; the positive sense of every axis, angle and signed quantity drawn, so that the sign of each
  term can be read from the figure.
- Symbols that cannot be drawn as a geometric object (time, a material coefficient, an inertia, a rate) are still
  attached to a figure: annotate them where they act or apply (a coefficient at the interface or element it belongs
  to, an inertia at its body or axis, time on the plot axis or on the animation's clock).
- Look at the page: render it with `pjl/render.py` (light, `--dark`, `--phone`; animations with `--at` at several
  times; `--select` for each figure), open the PNGs and fix what is wrong before finishing. The Judge does the same.
- Diagrams: the governing relations of the claim are stated, and wherever geometry, axes or
  directions matter, a labelled diagram of the system shows every quantity they use: the bodies
  (or fields, fluids, signals), the coordinate axes, every vector quantity as an arrow with its
  symbol, the distances and angles the relations use, the direction of the motion or flow
  explained. For a contact or manipulation case that is a free-body diagram with the forces,
  torques and lever arms; other claims (an integrator, a sensor model, an actuator, a fluid) draw
  their own system in the same spirit. To scale from logged numbers where practical; the caption
  states the scale. Inline SVG preferred; draw arrowheads as paths (no `<marker>`,
  no `url(#id)` or `<use>` references).
- Animations, when they show something a still figure cannot (a mechanism evolving in time,
  measured quantities drawn onto a diagram): SVG `<animate>`/`<animateTransform>` or CSS
  keyframes with values sampled from the logs, or a short mp4 (≤ 3 MB) rendered from logged
  data (at most `video_max_mb`), as `<video src="evidence/<file>.mp4" controls muted loop playsinline>`. The caption
  states the playback speed and the data source. Never decoration.
- The template's content is a worked placeholder (marked as an example in its source); only its
  section ids and display rules are required, not its kind of physics or its figures.
- Content: derive from first principles, for an undergraduate physics major, why the observed
  behaviour is wrong and what the fix could be, with a worked number from this scene; one table
  row per alternative with the figure or number that refutes it; what remains open.
- Citations: figures, equations and table rows that use a real-world number cite it `[S#]`
  (same numbers as `## sources` in `case.md`); evidence is cited `[E#]`, listed in `sources`.
- Self-contained: inline CSS, no scripts, no external fonts or network; images and videos as
  relative paths into `evidence/` (the card inlines them).

## verdict.md (orchestrator: the human's reply to the card, verbatim)

The card shows the case and the section "Proposed correction (used for the 'corrected' video)":
`demo.diff` in full and `## demo_correction`. The reply is exactly one line, one of:

```
ACCEPT <id> | BASE yes
ACCEPT <id> | BASE no: <reason>
REJECT <id>: <reason>
STOP
```
`<id>` is the case id. `ACCEPT`: the bug is real; the Corrector runs. `BASE yes`: the demo
correction is the accepted starting point for the Corrector (still to be made general and
measured). `BASE no: <reason>`: the Corrector must not build on it and designs from the cause,
taking the reason into account. `REJECT`: not accepted; the round ends. `STOP`: the loop stops.

The orchestrator may add a line `date: YYYY-MM-DD` (the day of the reply); without it, the export
uses the day the file was last written. Only the verdict line and that date are published
(`pjl/export.py`); any other text in the file stays in the workspace.

## review.md (Judge, only when the explanation fails its check)

```markdown
# Review <scene>-RNN
- <section id> | <what fails: diagram, equation, number, source, text limit or standard> | <what is right or required>
```

## ruling.md

`card.py` reads only the `## answers` rows that start with `| Q1 |` … `| Q7 |` and have `yes`,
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

## upstream_status
<Upstream head at fix time (commit <sha>): the pinned commit, or what changed since in the files of each part and whether the part is still there. Related issues/PRs with links, or "none found" and what you searched.>

## tests
<Commands. Results before and after: passed/failed/skipped counts; any new test.>

## generality
<Where the bug's situation occurs across the simulator (environments, robots or agents, objects, model files), how it was
found (commands), and for each: covered by the fix or not, with evidence. What the fix does where the situation
does not occur. For a parameter fix: the condition that applies it, where it is true and false, and bit-identical
trajectories where it is false.>

## cost
<Commands. Interleaved, repeated runs without vs with the fix: every wall_s and peak_rss_mb value, for this scene
and each other environment (bug occurs / does not occur). Medians, spread (noise), difference in % (run-time limit: at most `runtime_limit_pct` above, default 5 %, on every
environment, including where the fix is active). Where there is a cost: why it is needed and why it is as small as it can be.>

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
<Title on the first line, then the body, in upstream's style.>

## review_answers
<Only after a return: one line per point of fix_review.md: <n> | <what you did> | <evidence: file, command or section>>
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

## checks_run
```bash
<every command you ran, in order, each followed by a comment with its result in one line>
```
````

## send_verdict.md (orchestrator: the human's reply to the fix card, verbatim)

After the Reviewer approves, the orchestrator builds the fix card (`python3 pjl/card.py --fix
pjl/fixes/<fix-id>` -> `send_card.html`: the before/after video made with the fix, the case's
explanation, `fix.diff`, the Reviewer's F1-F5, `## cost`, `## level` and `## pr_text` of `fix.md`)
and shows it to the human. The reply is one line, written verbatim to
`pjl/fixes/<fix-id>/send_verdict.md`:

```
SEND <fix-id>
HOLD <fix-id>: <reason>
```
`SEND`: the human verified the finding and this correction and allows the upstream PR. It is then
opened by the human, or by the orchestrator only on the human's explicit instruction, from the
human's account. `HOLD`: not sent; the reason is kept. A later decision is appended as a new line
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

Written by `python3 pjl/improve.py --repo <SolveSim2Real checkout>`: the generalised lessons of
`lessons.md` (case and fix ids removed), the roles' `framework_feedback` lines, the first line of
every `BLOCKED.md`, and the user's own suggestions (asked at the end), plus a `## Proposed changes`
section for the user to edit. It also prepares a local branch `improve/<run id>` in the checkout
with the proposal under `frameworks/physicist-judge-loop/proposals/` and the PR text in
`pjl/improvement_pr.md`. Nothing is committed, pushed or opened without the user's go-ahead.

## history.md entry (orchestrator, one per round, append only)

```markdown
## RNN <candidate short title>
- case: <scene>-RNN (C<nn> of candidates.round-NN.md)
- parts: <none | P1 <one line>; P2 <one line>>
- outcome: <accepted | rejected by the human | not a bug (Judge) | withdrawn (Investigator) | blocked (<role>)>
- reason: <verbatim: the human's reason ("none given" if none), the Judge's deciding_reason, or the first line of WITHDRAWN.md / BLOCKED.md; "-" if accepted>
- fix: <scene>-FNN approved | <scene>-FNN rejected by the Reviewer: <the first `no` row's reason> | <scene>-FNN blocked (<role>) | none
- send: SEND | HOLD: <reason, verbatim> | not asked (no approved fix)
```

## lessons.md line

```
- <generalized rule, may name a question> | <scout/investigator/judge/corrector/reviewer> | <accept/reject/approve> | <case id or fix id>
```
The Judge writes one per human verdict (`accept`/`reject`, case id); the Reviewer writes at most one
per fix review (`approve`/`reject`, fix id), with role `corrector` or `reviewer`.
Struck-through (contradicted by a later verdict):
`- ~~<old rule> | judge | accept | <scene>-R01~~ (contradicted by <scene>-R03)`
