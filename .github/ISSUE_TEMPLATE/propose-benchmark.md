---
name: Propose a benchmark
about: Suggest an open simulated robot benchmark for the registry
title: "Benchmark: <name>"
labels: benchmark
---

The registry holds unsaturated benchmarks that current models are far from solving and that are in
active use, chosen by the maintainers (see `registry/SOURCES.md`). Proposals are welcome.

**Name, repository and paper:**

**Simulator and physics engine** (and whether the engine is open source):

**Licence:**

**Number of cases** (tasks or task variants, each one simulation), and where the full list comes from:

**Best reported score on its standard protocol** (with a link), and how far it is from the maximum:

**Recent use** (papers, leaderboards or model releases evaluating on it in the last year):

**Last release or push**, and whether its maintainers merge corrections from outside (a link to a recent one):

Optionally, open a pull request adding `registry/benchmarks/<id>.json` with the full case list and
its `saturation` and `activity` objects (`python3 tools/validate.py` checks it).
