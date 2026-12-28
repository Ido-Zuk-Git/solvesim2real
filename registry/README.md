# Registry

The data behind the coverage map and the tracker. Everything here is JSON, checked by
`python3 tools/validate.py`.

## `benchmarks/<id>.json`: the seeds
One file per open simulated robot-evaluation benchmark, listing **all of its cases**; each case
is one simulation to verify. The launch set: 7 benchmarks, 2,332 cases, chosen by the maintainers
from 39 surveyed ([SOURCES.md](SOURCES.md)); one of them, robosuite, is listed as an exception to the
selection rule and says why in `selection_exception`. The file name is the benchmark `id` (kebab-case). Shape (only `id`, `name`,
`activity` and `cases[].id` are required; [`schema/benchmark.schema.json`](schema/benchmark.schema.json)):
```
{id, name, url, website, repo, paper, year, last_release, simulator, engine, engine_open_source, simulator_repo,
 license, robots[], used_by[], recent, selection_exception, n_cases, case_unit, case_list_source, case_list_complete,
 cases: [{id, name, suite, description}], notes, saturation {status, best_reported, source, note}, activity {status, checked, note}}
```
`simulator_repo` is one URL, the simulator's source repository (more detail goes in `notes`); a run works on, and sends corrections to, `repo`, `simulator_repo` or one of the optional `upstream_repos[]` (e.g. the physics engine's), which a maintainer adds; `tools/init_workspace.py` copies it into the workspace's `SIMULATION.json`. `website` is the benchmark's own site (its homepage, or its repository when it has none); the website has no page per
benchmark and links each benchmark there, in a new tab. An optional `saturation {status, best_reported, source, note}` says whether top models still leave
room on the standard protocol (`status`: not_saturated, saturated, borderline, no_standard_score for a
training suite without a standard score, unknown when no recent score was found). `selection_exception`
is set only for a benchmark listed although it does not meet the selection rule, and says why. Where each list
comes from, the licence flags, the benchmarks left out and why, and where to start:
[SOURCES.md](SOURCES.md).

### Priority: which benchmark to suggest first
A correction only helps once it is merged, so benchmarks are suggested by how likely that is. Each has one label;
`python3 tools/open_cases.py` lists them in this order, and the start prompt suggests from the top:

| Label | In the last 90 days |
|---|---|
| `active` | commits, and corrections from outside contributors merged |
| `internal_activity` | commits, but no merged outside correction found |
| `dormant` | neither |

Look at the default branch and merged pull requests of `repo` and `simulator_repo`, and take the better of the two:
a correction may go to either. A maintainer sets `activity.status` by hand, with the date in `checked` and the evidence in
`note`; check again when the date is more than about 90 days old. A label orders the suggestions and closes nothing:
cases of a dormant benchmark stay open, and its runs and upstream PRs are recorded and tracked as before.

## `removed.json`: benchmarks taken out
A saturated benchmark no longer separates models: its file is deleted from `benchmarks/` and an
entry is added here (`id, name, url, n_cases, reason, date, best_reported, source, rule, note,
derivatives[]`; [`schema/removed.schema.json`](schema/removed.schema.json)), so the site keeps
showing it under "Removed as saturated". Deleting a benchmark file that has no progress records
needs no other change; the validator refuses a removed id that still has a file. `engine_open_source: false` (CoppeliaSim, Isaac Gym) is shown on
the site as "engine closed": corrections can only go to the benchmark's own code there.

## `progress/<benchmark>/<case slug>.json`: one record per simulation with work on it
The case slug is the case id with every run of characters outside `A-Za-z0-9._-` replaced by `_`.
A record holds every run made on that simulation, by any framework, in the framework-neutral form
of [the framework contract](../frameworks/README.md#the-framework-contract)
([`schema/progress.schema.json`](schema/progress.schema.json), `schema_version` 2):
```
schema_version, benchmark, case, scene, notes,
runs[]: id, framework {id, version, commit}, contributor, status, started, updated, results_dir, note,
        agents {<slot of the framework's agent_signature>: {status: recorded|not_run_yet, cli, model, tested_template, note}},
        simulator {name, version, repo, branch, commit, commit_date, engine, engine_version, python},
        phases[]: {phase, round, finding, status, started, ended, duration_s, agent {cli, model, tested_template},
                   outcome, launches[] {nn, agent, start, end, duration_s, exit, note}, note},
        findings[]: {id, title, claim, status,
                     explanation,                                     (path in results_dir, or https URL)
                     videos {before, after | side_by_side, made_with: correction|demo, note},
                     human_verification {by, finding_real, finding_date, correction_ok, correction_date, note},
                     correction {id, status, diff, branch, review {outcome, by, summary}, cost_pct, level},
                     upstream_pr {url, state, created_at, merged_at, closed_at, author, last_checked},
                     contributor, links [{label, href}]},
        framework_detail {...}                                        (defined by the framework; the site shows only its candidates' titles)
```
- Phase ids and agent slots come from the run's framework manifest
  (`frameworks/<id>/framework.json`); the validator checks the record against it.
- The validator enforces the contract. An `upstream_pr` needs a human verification first: by a
  GitHub handle, finding real, correction may be sent, dated. It also needs the explanation, videos
  made with the correction, an approved review and the contributor. The PR's `created_at` must not
  precede the correction's verification. Explanation files and videos inside a results folder are
  checked too (no scripts, no external requests, the five required contents; MP4/H.264, 3 MB).
- The state of a simulation (**open, in progress, finding verified, PR open, PR merged**) and the
  counters are derived from the findings, never stored (`tools/ss2r_registry.py`: `status`, `counters`).
- `upstream_pr.state`, `created_at`, `merged_at`, `closed_at`, `author` and `last_checked` are
  written by `tools/track_prs.py`. A contributor sets only the `url` (`tools/check_ownership.py`
  refuses the rest), and a run is credited to whoever opens its pull request.
- Ids start with a letter or digit and hold at most 64 of `A-Za-z0-9._-`; a record is at most 1 MB.

## `vouched.json`: runs whose finding texts may reach agents
`{"runs": {"<benchmark>/<case slug>/<run id>": "<hash>", ...}}`: a maintainer has read the titles and claims of these
runs' findings. The hash is of those texts, so a run whose texts change counts as unread. `python3 tools/vouch.py`
lists the unread runs, shows their texts and writes this file. `tools/init_workspace.py` hands every new run the findings already known on its simulator,
and agents that can run commands read them; for a run that is not listed, or has changed, it leaves title and claim out.

`progress/robosuite/lift.json` is the run the Physicist–Judge Loop was developed on: robosuite Lift
(scene `cube_lifting`). Its finding was verified by @Ido-Zuk-Git and its correction was sent upstream as
https://github.com/ARISE-Initiative/robosuite/pull/876 (open as of 2026-12-14); the results are in
`contributions/robosuite/lift/2026-12-14-r1/`.
