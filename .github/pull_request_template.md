<!-- Pick the type and delete the other checklists. See CONTRIBUTING.md. -->

**Type:** simulation correction / framework or tools / new framework / agent template

### Simulation correction
- [ ] This pull request holds one run (its record and its results folder) and nothing else; a proposal or tool change is a separate one
- [ ] The correction in the results folder is the one sent upstream (same changed lines)
- [ ] One progress record `registry/progress/<benchmark>/<case slug>.json` with my run added (earlier runs kept)
- [ ] Every agent slot of the framework recorded, or marked not run yet
- [ ] Results folder `contributions/<benchmark>/<case slug>/<run id>/` within the size limits; heavy files linked in `LINKS.md`
- [ ] Every verified finding has its explanation file (one HTML file, no scripts, no external requests)
- [ ] For an upstream PR: a human verified the finding and the correction before it was opened (`human_verification`, both answers yes and dated; naming the verifier is optional); before/after videos made with the correction (MP4, H.264); review approved (all answers yes); run-time cost at most 5 %; upstream PR URL; my GitHub handle
- [ ] No agent opened the upstream PR on its own
- [ ] No personal or machine-specific data (home paths, user names, tokens)
- [ ] `python3 tools/validate.py` passes

Upstream PR (if any):

### Framework, tools, site, agent template or improvement proposal
- [ ] `python3 -m unittest discover -s tests` passes
- [ ] An improvement proposal (`frameworks/<id>/proposals/`) holds generalised rules only: no case data, paths or names
- [ ] A changed method bumps the framework's `version`
- [ ] A new agent template is `"tested": false` unless this PR reports a real run with it

### New framework
- [ ] `frameworks/<id>/` with README, `framework.json` (phases, agent signature, contract, result files, exporter, improvement) and its own agent setup
- [ ] Meets the framework contract in `frameworks/README.md`: explanation file, before/after videos, human verification before any upstream PR, the correction standards, the end-of-run improvement proposal
- [ ] An example run or dry-run walkthrough
