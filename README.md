# SolveSim2Real

[![validate](https://github.com/Ido-Zuk-Git/solvesim2real/actions/workflows/validate.yml/badge.svg)](https://github.com/Ido-Zuk-Git/solvesim2real/actions/workflows/validate.yml)
[Website: solvesim2real.com](https://solvesim2real.com)

**Make the simulators that robot learning is evaluated in match reality.**

Open robot-learning benchmarks are run in simulators, and simulators sometimes get the physics
wrong: a grasped object that slowly turns, a joint stronger than the real motor, a contact that
slides when it should stick. A policy that scores well there may be scoring on the bug.

SolveSim2Real treats **every case of an open benchmark as a simulation to verify**. It starts
with five unsaturated open benchmarks that current models are far from solving (BEHAVIOR-1K,
RoboDojo, Isaac Lab-Arena, RoboCasa365, LIBERO-PRO), one candidate pool, the Robocurve tasks
(no licence; engines differ by task), and robosuite, listed as an exception to the selection rule
because it is the simulator underneath RoboCasa and LIBERO-PRO: 2,332 cases. How they were
chosen from 39 surveyed, and how to propose another: [registry/SOURCES.md](registry/SOURCES.md).
Contributors run a *framework* (a method carried out by coding agents) on one case. For every
finding it delivers an explanation file, before/after videos and a general correction. A human verifies the finding and the correction before the contributor
sends the correction upstream. The registry here records the progress of every simulation, and the
website shows it.

Frameworks are simulator-agnostic: a framework is pointed at a simulation and its agents set it up.
The Physicist–Judge Loop has so far been run on one simulation: robosuite Lift on MuJoCo. It found
one physics error that a human verified, and its correction was sent upstream as
[robosuite pull request 876](https://github.com/ARISE-Initiative/robosuite/pull/876) (open as of
2026-12-14); the website shows it like any other case. Runs on the listed simulations are what contributors are invited to
produce.

```mermaid
flowchart LR
  B["Benchmark registry<br/>every case of every<br/>open benchmark"] --> O["Open simulation<br/>(one case)"]
  O --> F
  subgraph F["A framework runs, with the coding agents you choose"]
    direction LR
    F1["find a<br/>suspected bug"] --> F2["prove it<br/>(explanation,<br/>videos)"] --> F3["correct it<br/>(general fix)"] --> F4["review<br/>the fix"]
  end
  F --> H{{"A human verifies<br/>the finding and<br/>the correction"}}
  H --> P["Upstream PR<br/>to the simulator"]
  P --> M["Merged"]
  M --> T["Tracked on<br/>solvesim2real.com"]
  F -. "progress record +<br/>results (a PR here)" .-> T
  F -. "improvement proposal<br/>(a PR here)" .-> I["Better<br/>frameworks"]
```

## Structure
| Folder | What it holds |
|---|---|
| [`frameworks/`](frameworks/README.md) | The frameworks and **the framework contract** (per finding: an explanation file, before/after videos, a human verification before any upstream PR). Each framework has its own README, a manifest and its own way of asking which agents to use. The first is the [Physicist–Judge Loop](frameworks/physicist-judge-loop/README.md); more are welcome. |
| [`registry/`](registry/README.md) | `benchmarks/`: the launch set, with all their cases ([how they were chosen](registry/SOURCES.md)). `progress/`: one record per simulation that has work on it. `removed.json`: benchmarks removed as saturated. `schema/`: the JSON Schemas. |
| [`contributions/`](contributions/README.md) | The results of each run (cases, evidence, fixes), size-limited; heavy files are linked. |
| [`agents/`](agents/README.md) | Shared command templates for coding-agent CLIs (Claude Code, Codex, ...), marked tested or untested. |
| [`tools/`](tools) | `init_workspace.py`, `validate.py` (the CI check), `track_prs.py` (follows upstream PRs until merged). |
| [`site/`](site) | The static website generator (`python3 site/build.py`). |

## Quickstart
```
git clone https://github.com/Ido-Zuk-Git/solvesim2real && cd solvesim2real
python3 tools/init_workspace.py ../my-workspace --framework physicist-judge-loop \
    --benchmark <benchmark id> --case <case id>
```
Or paste [START_PROMPT.md](START_PROMPT.md) into your coding agent: it does these steps with you.
You will be asked which coding agent (and model) to use for each of the framework's agent slots;
the framework suggests a starting point. At the end of a run it asks what should change in it. Then follow the framework's README. The tools in
`tools/` and `site/` need Python 3.10+ and nothing else; a framework's own needs are in its README
(the Physicist–Judge Loop's video and page renders use ffmpeg and a headless browser).

## Contributing
Three ways: **correct a simulation**, **improve a framework** (or the tools, the agent templates,
the site), or **contribute a new framework**. See [CONTRIBUTING.md](CONTRIBUTING.md). Credit goes
to the contributor of each fix, and the upstream pull request is tracked until it is merged.

## License
Copyright 2026 The SolveSim2Real contributors. Licensed under the [Apache License, Version 2.0](LICENSE)
(see also [NOTICE](NOTICE)). Results under `contributions/` are covered by the same license unless
a folder states otherwise; corrections sent upstream follow the simulator's license. The benchmark
files list only names, ids, short descriptions and links of the benchmarks' tasks (for the
Robocurve tasks, no descriptions: their repository has no licence).
