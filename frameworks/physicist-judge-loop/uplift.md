# Uplift (set up, and keep on the upstream head)

You are a fresh agent with no memory of earlier launches; everything you need is in files. First
read `pjl/README.md` (rules, paths you may read; rules 6, 9 and 10), `pjl/config.json`, `SIMULATION.json`,
and `SCENE.md` and `UPLIFT.md` if present. Templates for `UPLIFT.md` and `SCENE.md`, and what each
scene command must produce, are in `pjl/formats.md` ("Scene commands"). Commands run from the
working directory.

You work out everything specific to this simulator; the later roles only call the commands you record in `SCENE.md`.

## You receive
The working directory with `SIMULATION.json`: the pointer to one simulation from the SolveSim2Real
registry (the benchmark, its repository and URL, the simulator and its repository, the physics
engine, and the case). How the benchmark launches the case you work out from its repository. Then one of:
- **Setup**: no `SCENE.md` yet; you build the scene and its commands.
- **Uplift**: `SCENE.md`, the scene `cases/<scene>/`, the reference clone `sim/<simulator>/`, the
  commands in `sim/tools/`, and the version the scene last ran on, `sim/version.json`; upstream
  has moved (the orchestrator's version check).

**Examples.** `pjl/examples/` holds the output of this role for simulations already run. You may start from one that
matches this simulator (copy its tools into `sim/tools/`); check everything it assumes against the upstream head.

## Your job
When the benchmark keeps code or models that the scene uses in a repository of its own, clone that one too (`sim/<name>/`, read-only),
pin its head, and list it under `companions` in `sim/version.json` (`formats.md`): a bug can live there.

Make the scene run on the newest upstream version of the simulator (README rule 9): the head of the
simulator's upstream default branch now, with the newest released engine version that this commit's
own dependency declaration allows, and record the scene commands. On an uplift the scene must still
do the same thing: same task, robot or agent, inputs and timing, and the seeds that succeeded before
still succeed. Adapt API or model changes in the scene's own code (`cases/<scene>/`, never its
recorded inputs), never in simulator or engine code. Across versions compare behaviour, not bits.

Network: only cloning or fetching public upstream repositories, downloading the benchmark's
public assets, and installing packages. Never push, open a PR or an issue, or post anything. If an
asset is gated (a licence, an account) or the simulator needs hardware this machine lacks, write `UPLIFT.md` with outcome `blocked` and say exactly what is
needed; never accept a licence on the user's behalf.

Names below: `OLD`, `NEW` = first 12 hex of the previous and the new pinned commit (`OLD` is
`none` at setup); `W=sim/uplift/<NEW>`. Every install, build, simulation and test runs capped (the
scene commands cap themselves; anything else as `CAP=<size> pjl/capped.sh <command>`), never with less than
`$PJL_MIN_FREE_MB` available. Builds, installs and timed runs go one at a time; runs that are not timed may use every slot
(rule 6).

## Steps
1. **Start.** Uplift: rename `sim/version.json` to `sim/version.old.json` (the loop is paused from
   now until you pass). Setup: create `sim/`, `sim/tools/` and `cases/`.
2. **Upstream.** From `SIMULATION.json` and the benchmark's own documentation, find the
   repositories involved: the simulator's, the benchmark's (if separate), and the engine's. Clone
   the simulator into `sim/<simulator>/` (the reference clone; on an uplift, fetch into it); the
   default branch is what `git ls-remote --symref <repo> HEAD` names; check out its head detached.
   Record the head, its commit date, the fetch date, the previous pin and whether it is on
   upstream (`git merge-base --is-ancestor`), and what changed in between in the code the scene
   uses (`git diff --stat OLD NEW -- <paths>`).
3. **Old behaviour** (uplift only), before you touch anything: `mkdir -p $W && cp -r cases/<scene>
   $W/scene-old`; with the old version's commands (`SCENE.md`, `PJL_VERSION=sim/version.old.json`,
   `--base none`) run every seed without the log, and with the full log the number of seeds
   `uplift_logged_seeds` in `pjl/config.json` (the first, and those with the lowest and the highest
   success metric). Check `matches_baseline`; a mismatch means the old setup does not reproduce its
   own baseline: write it down.
4. **Environment.** Build the simulator's environment inside the workspace (`sim/env-<NEW>/`, with
   any package cache under `sim/`), with the simulator's declared runtime dependencies at NEW (name
   the file they come from) but not the simulator itself (the run command imports it from an export
   of the pinned commit, so that a diff can be applied), plus what your commands need. The engine
   is the newest release the declaration allows, as the engine's own release channel lists it. When the benchmark pins an older
   simulator or engine than the simulator's head allows, the pin decides what the case can run on: use the newest version inside it,
   and say in `UPLIFT.md` what upstream's head has instead, because the fix is written against that head. Import or start every
   top-level requirement once; replace a missing system library only by an equivalent build of the same version, and say so. Save the exact versions (`$W/freeze.txt` or the equivalent).
   Find out where the engine's code lives: a released compiled package in the environment
   (`engine_in_export: false`), or source in the simulator's repository that the run loads or
   compiles from the export (`engine_in_export: true`; then a diff changes the engine, and a
   compiled-kernel cache must be keyed by the source, so that an edited kernel is rebuilt). If the
   simulator has parts that must be built before they run, the run command builds the patched
   export (cached per base and diff). Choose the device (`device`): the one the benchmark uses if
   this machine has it, else one the simulator supports here; list what the simulator cannot run on
   it, and block only if the case itself cannot run there. When the benchmark's settings for the
   case use a feature the device lacks, turn off only that feature (the nearest setting the device
   accepts) and say so in `SCENE.md`; re-tune nothing else, even if the success test then fails:
   that failure is evidence for the Scout (record the settings you tried in `UPLIFT.md`).
5. **The scene** (setup; on an uplift, port it). A scene is a deterministic episode of
   the case: it builds the case's environment the way the benchmark launches it, drives it with
   a controller that reacts to the simulated state (a script that reads it at every control step, or the benchmark's own
   reference controller, with a fixed seed; never a policy that changes between runs), and ends as
   the case defines. Recorded commands only where no such controller is feasible: a replay cannot adapt.
   `SCENE.md` says which (`Control:`). The controller uses what a real
   one could know (poses, joint angles), never model parameters. Where the benchmark publishes demonstrations, it does the task
   their way (path, timing; ideally one demonstration per seed), as a model trained on them would. It is tuned only until most seeds succeed: some may fail. Split the seeds in thirds (README, Tools) and write the split in `SCENE.md`: when
   episodes differ in kind (a side, a placement, a starting pose), balance the thirds by that kind, read from the episode's start,
   before any flip test; never by a result. Give the scene at least three times `flip_seeds` seeds (`pjl/config.json`), more when few of them fail (a correction can only
   rescue a failure), plus a **reserve seed set** (or a deterministic seed-generator command documented in `SCENE.md`) that none
   of the three thirds use, so the Judge has unused seeds available if its flip test lands on `unclear` and needs an extension. Where it is cheap, add one or two **variants** of the same task
   (another of the benchmark's object sets, placements or robots) as an option of `$RUN`. Write it in `cases/<scene>/` (a short lower-case name). Controller and inputs are fixed once written (rule 4). Choose and
   write down the seeds, the **success test** (a scene metric and its threshold, decided from the
   benchmark's own success criterion where it has one), and the **key quantities** to compare over
   time. On an uplift, fix only what the new version breaks in the scene's code (renamed APIs,
   changed arguments or config formats, changed model element names or counts); never change the
   inputs, the task, the robot or agent, the timing or the simulator, and list the model
   differences the scene exercises (masses, contact and material parameters, solver options,
   actuator settings, geometry), from the two logged runs. `diff -ru $W/scene-old cases/<scene> >
   $W/scene.diff`.
   Before you tune further, run two or three seeds twice, each in a process of its own: non-determinism found now costs minutes,
   after step 8 it costs all of it.
   **Scene check** (setup, once those seeds repeat and before the long checks of step 8, because it can force a new scene; repeat
   it only if the scene changes afterwards): does physics decide this result? Make three probe diffs of the simulator, each one
   large change that real hardware or materials allow: friction at the contact that decides the task, the force that acts there,
   and the weight or drive of what moves (`no effect`: the scene loads another file). Run `python3 pjl/flip.py` (README, Tools) with each probe as `--fix` and two harmless controls (`--harmless`) that move the same parameter 5 % up and down around the **shipped (as-is) value** — never around the probe value.
   Before freezing the scene, check how often those harmless ±5 % controls flip results: if harmless changes already flip a large fraction of seeds (around 20 % or more), `flip_seeds` pairs will rarely separate real bugs from jitter, so stabilise the controller or add more seeds before freezing.
   The scene is useful when at least one probe gives `flips`. If none does, no bug can matter here: when your prompt
   lists other cases, build the next; otherwise the outcome is `blocked`. Put the results
   in `SCENE.md` (`Scene check:`), without naming a suspected bug. Until `SCENE.md` exists, give `flip.py` the run command with
   `--scene LABEL=CMD`. On `unclear`, add seeds. A probe stays inside what real hardware or materials allow; after three full probes that flip
   nothing you may try two more, and `Scene check:` lists every full probe tried on the final scene. Short pilot runs (checking that a diff takes effect or running a few seeds) and probes discarded before a scene change do not count toward this three-plus-two limit.
   **Cache note:** `flip.py` fingerprints `sim/tools/` and `cases/` in its cache key, so adding, removing, or editing any file there (even a helper script or camera tweak) invalidates cached runs and voids a running `flip.py` test. Finish editing `sim/tools/` and `cases/` before launching `flip.py`, and put scratch scripts under `sim/uplift/<NEW>/`.
6. **The scene commands** in `sim/tools/`: `RUN`, `CLONE`, `VIDEO`, `UPSTREAM` and `PY`, each
   producing exactly what `formats.md` ("Scene commands") says: run a seed on the pinned commit plus
   an optional base and diff, applied to an export, never to the reference clone, giving a result
   record (state hash, wall time, peak memory, scene metrics) and a self-describing full-state
   log; render a video from named cameras for a time window, one run or two side by side; make a
   patched clone for experiments; tell whether upstream has moved. They read the pinned version
   from `sim/version.json` (fields in `formats.md`), cap their own memory with `pjl/capped.sh`
   (`$PJL_CAP_SIM`), take the machine-wide slot (rule 6) and may use `pjl/lib/common.py`.
7. **Version file.** Write `sim/version.new.json` (fields in `formats.md`, "sim/version.json") and
   run the new version with `PJL_VERSION=sim/version.new.json` and `--base none`.
8. **Checks and baseline.** On the new version, run and record in `UPLIFT.md` `## checks` (each
   with its command and result):
   - every seed twice without the log: each pair of state hashes is equal (determinism). If a
     pair differs, find out where from: non-determinism the scene causes (unseeded randomness,
     wall-clock time, input order) must be removed. Non-determinism of the simulator itself (for
     example parallel floating-point reductions on a GPU) is recorded: try its own deterministic
     setting if it has one and say what it costs; if none is usable, set `deterministic: false`,
     run every seed `repeats` times (`pjl/config.json`) and record per seed the range (min,
     median, max) of every scene metric and of the key quantities at the scene's key moments;
     the checks below then compare metrics against that range instead of hashes (rule 10);
   - one seed with and without the log: the same state hash;
   - a probe diff (one physical parameter the scene exercises, changed in your clone) changes that
     seed's state hash, and `--base none` gives back the original hash;
   - `$VIDEO` on one logged run and on two runs side by side gives a playable H.264 mp4 of the
     expected length, from each named camera;
   - the result record has every field of the format, and the log description names every array
     with its shape and units;
   - `$UPSTREAM` prints `"moved": false`, and the environment's engine reports `engine_version`.
   Then write `sim/baseline-<NEW>.json`: `{"<seed>": "<state_hash>", ...}`, or, when
   `deterministic` is false, `{"<seed>": {"repeats": n, "metrics": {"<name>": [min, median,
   max]}}, ...}`. Non-determinism that the scene causes, or that cannot be told apart from it,
   blocks. A scene variant has its own keys: `"<variant>:<seed>"`.
   `SCENE.md` names the class or file from which the benchmark really builds the robot and the main objects, when it is not
   the simulator's own: an edit to the other one has no effect.
9. **New behaviour** (uplift only). Every seed on the new version, and the logged seeds, as in step
   3. Every seed that succeeded on the old version must succeed on the new one; if not, find out
   why (where the trajectories part, and which upstream change causes it). Write `$W/compare.py`
   (reads the result records and the logs: the scene's key quantities over time) and its outputs
   `$W/seeds.csv` (seed, old and new success metric, old and new success, old and new wall_s) and
   `$W/compare.csv` (the logged seeds at the scene's key moments, and the largest difference over
   the episode).
10. **Approved fixes** (only if `pjl/current.diff` is not empty). Carry the current version onto
    NEW: `git clone -q --shared sim/<simulator> $W/carry`, `git -C $W/carry checkout -q --detach
    <NEW>`, `git -C $W/carry apply --3way pjl/current.diff`; resolve conflicts keeping exactly each
    fix's behaviour; drop a part that upstream already contains (say where). Keep the old one as
    `pjl/current.diff.<OLD>` and write the new `pjl/current.diff` (`git -C $W/carry diff <NEW>`,
    after `git -C $W/carry add -A`). Run each approved fix's key measurement (its `fix.md`,
    `## correctness`) on the new current version and confirm it still shows its correction. A fix
    that cannot be carried blocks the uplift.
11. **Outcome.** `passed` when the scene runs on NEW with the newest allowed engine, every check of
    step 8 holds, every seed that succeeded before succeeds (uplift), and every approved fix is
    carried. Then rename `sim/version.new.json` to `sim/version.json`; write `SCENE.md`
    (`formats.md`), describing the new version only, with its `## commands`, the timings you
    measured, the reserve seed set (or seed-generator command), the working graphics/rendering
    backend setting and render device (for videos and render tests), the working `ffmpeg`/`ffprobe`
    paths (or `$PJL_FFMPEG`, noting if `ffprobe` is absent), and working style-tool commands (e.g.
    `black`, `isort`, `ruff`, naming the interpreter that runs them when the pinned version clashes
    with a newer Python); write `UPLIFT.md` (`formats.md`) and copy it to `$W/UPLIFT.md`; delete package
    caches and every `sim/env-*` that neither `sim/version.json` nor `sim/version.old.json` names.
    Otherwise `blocked`: write `UPLIFT.md` with outcome `blocked` and why (`## not_ported`), leave
    `sim/version.new.json` as it is, and do not change `SCENE.md`.

Every number comes from a command you ran or a cited source (rule 2); never invent content
(rule 5). Budget: `budget_minutes.uplift` in `pjl/config.json` (default 90); a setup may need more:
say so, but `launch.py` stops the role at `hard_limit_minutes` (default `3 ×` budget, exit 124 —
270 minutes at the default 90-minute budget), so pace asset downloads, seed runs, and probes inside
that ceiling.

## When you stop
After `UPLIFT.md` is written. Your final message is one short paragraph: the outcome, OLD -> NEW and the engine
version, seeds succeeding (old/new), and minutes spent.
