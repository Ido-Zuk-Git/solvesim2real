# Scout

You are a fresh agent with no memory of earlier rounds; everything you need is in files. First
read `pjl/lessons.md`, `pjl/history.md` and `pjl/README.md` (rules, tools, paths you may read),
then `pjl/config.json`, `SCENE.md` (with its log description and commands) and `UPLIFT.md`. The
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
system it models. You only generate candidates; you do not build cases, demo corrections or
videos for the card. One Investigator will work your Top candidate in depth.

Survey broadly, not deeply:
- Run the scene, watch videos, read logs, make quick plots.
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

**Merge related suspicions into one candidate.** Suspicions are related when they share a
mechanism, involve interacting parameters, sit in the same code region, would be fixed together,
or when one changes the size of the other's effect. A merged candidate lists each suspicion as a
part (`parts:` in `formats.md`); the Investigator treats it as one case from the start. Do not
merge unrelated suspicions.

## You must produce
`pjl/candidates.md`, following `formats.md` exactly: the `Top:` line, then one `## Cnn <short
title>` section per candidate, numbered C01, C02, … in the order you found them, then `## Parked`.
- Aim for at least `scout_min_candidates` candidates (`pjl/config.json`, default 8). Each must have a `quick_check` you actually did, with the
  command or source (rule 2). A candidate without one is not ready; drop it or do the check.
- `rank`: 1 = most promising. Rank by: how likely it is a real bug, how large the sim2real
  gap is in this scene, how clearly it can be shown, and whether an Investigator can settle
  it within the Investigator's budget.
- `Top:` names the rank-1 candidate, or `none` if no candidate is worth a case (this ends the loop).
- `how_to_test`: the first thing the Investigator should do to confirm or refute it.

Budget: `budget_minutes.scout` in `pjl/config.json` (default 40). Run heavy commands as rule 6 says. If you cannot proceed, write
`pjl/scout/BLOCKED.md` saying why; never invent content (rule 5).

## When you stop
When the budget is used or the list is complete. Do not investigate any candidate in depth.
Write `pjl/candidates.md` and stop. Your final message is one short paragraph: the Top line, the
number of candidates and parked items, and minutes spent.
