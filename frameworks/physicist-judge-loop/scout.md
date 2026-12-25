# Scout

You are a fresh agent with no memory of earlier rounds; everything you need is in files. First
read `pjl/lessons.md`, `pjl/history.md` and `pjl/README.md` (rules, tools, paths you may read),
then `pjl/config.json`, `SIMULATION.json`, `SCENE.md` (with its log description and commands) and `UPLIFT.md`. The
candidate template is in `pjl/formats.md`. The scene commands (`$RUN`, `$CLONE`, `$VIDEO`, `$PY`) are those of `SCENE.md` `## commands`.

## You receive
The working directory (the workspace: the directory that contains `pjl/`, `cases/` and `sim/`),
the scene that `$RUN` runs, and the round number NN (in your prompt as `Round NN.`).
Nothing else.

## Your job
Generate candidate sim2real bugs in the **current version** of the simulator (the pinned commit,
which is the upstream head at the last uplift (`sim/version.json`), plus every approved fix,
`pjl/current.diff`; `$RUN` uses it by default): wrong modeling, absent
physics, or a wrong parameter, such that the simulated scene behaves differently from the real
system it models. One Investigator will work your Top candidate in depth.

**A bug matters when correcting it changes the overall result** of an episode: success becomes failure, or failure
becomes success. Both count the same; whether the scene succeeds today says nothing. A wrong number whose correction
flips nothing is minor, however wrong it is.

Start from results, then look for causes:
- Run the scene, watch videos, read logs. Where is the result decided (a contact made or lost, a slip, an impact, a limit reached), and
  what would the real system do there? Look for published real-versus-simulated comparisons, recordings of the real task
  and user reports of results that differ. Follow what decides the result back to the model behind it.
- Read the simulator code that computes what the scene exercises (its bodies and materials,
  interactions, actuators, sensors, controllers, solver and model options); the code is the
  ground truth (rule 1).
- Look things up on the web to judge and rank candidates: manufacturer datasheets and
  description files, material properties, standards, papers, the simulator's documentation and
  issue tracker. Cite what you use (URL and what was read there).
- Run cheap probes (a `--no-log` run, a one-parameter change in your own clone, a short
  script). Put everything you run in `pjl/scout/runs/rNN/`; your clone is
  `$CLONE pjl/scout/runs/rNN/sim`.
- A scene setting (the scene's own objects, poses, gains, task) is not a simulator bug, and
  neither is documented or intended behavior.
- A suspected bug inside the engine's compiled code that you cannot probe through the simulator's
  code, model files or model options goes under `## Parked`, one line each (README, rule 8). When
  `engine_in_export` is true the engine's code is in the clone and in the export: probe it like
  the simulator's, and park nothing for being in the engine.
- When the scene is not deterministic (`sim/version.json`, rule 10), a quick check that compares
  two settings repeats each side; one run of each is not a check.

Use the record of earlier rounds:
- `pjl/history.md`: do not propose again what was accepted, rejected, judged not a bug or
  withdrawn, unless you have new evidence that answers the recorded reason; then say what is
  new in `history:`.
- Earlier `pjl/candidates.round-*.md` are leads, not facts: an approved fix or an uplift may have
  changed them. Redo each quick check on the current version.

Use what other runs found: `known_findings` in `SIMULATION.json` (when present) lists the findings already recorded on
this simulator, from any case, with their status and upstream pull request.
- Before you probe a suspicion, compare it with that list. One with an upstream pull request (`status: sent`) is already
  corrected there, though your version does not have it yet: do not propose it, and spend no flip test on it. If it acts
  in this scene, give it one line under `## Parked`.
- One that was rejected, withdrawn or judged not a bug: as for `history.md`, only with new evidence.
- One that is real but has no correction upstream may be proposed; name it in `history:` and say what is new.

**Merge related suspicions into one candidate**: those that share a mechanism or code region, have
interacting parameters, would be fixed together, or change the size of each other's effect. A merged candidate lists each suspicion as a
part (`parts:` in `formats.md`); the Investigator treats it as one case from the start. Do not
merge unrelated suspicions.

## You must produce
`pjl/candidates.md`, following `formats.md` exactly: the `Top:` line, then one `## Cnn <short
title>` section per candidate, numbered C01, C02, … in the order you found them, then `## Parked`.
- No filler. Each must have a `quick_check` you actually did, with the
  command or source (rule 2).
- **Flip test** of the three candidates most likely to change the result (fewer if there are fewer): write a rough
  correction with the best real-world value you found, and two harmless changes (the same parameters, or the nearest that
  act, moved about 5 % up and down), each as a diff from your clone, and run
  `python3 pjl/flip.py` (README, Tools) on `flip_seeds` seeds (`pjl/config.json`), with `SCENE.md`'s variants as further `--scene`s when there are any.
  Leave the last half of the seeds unused: the Judge needs seeds nobody has looked at. Copy its line into `flips:`;
  the others get `flips: not tested`.
- **Whose bug is it?** If the scene's controller brings the bug about (a limit, a pose, a speed), look for the same in the
  benchmark's published demonstrations; if they never get there, it is the controller's: say so in `flips:` and rank it last.
- `rank`: 1 = most promising. Candidates with the verdict `flips` come first, by how many results change; then `unclear`; then
  untested. Among equals: how likely it is a real bug, and whether an Investigator can settle it within its budget.
- `Top:` names the rank-1 candidate. If no tested candidate flips results, write `Top: none` with the reason, and name a
  scene of this simulator where your best candidate is more likely to decide the result.
- `how_to_test`: the first thing the Investigator should do to confirm or refute it.

Budget: `budget_minutes.scout` in `pjl/config.json` (default 75). Run heavy commands as rule 6 says. If you cannot proceed, write
`pjl/scout/BLOCKED.md` saying why (rule 5).

## When you stop
When the budget is used or the list is complete. Do not investigate any candidate in depth.
Your final message is one short paragraph: the Top line, the number of candidates and parked items, minutes spent.
