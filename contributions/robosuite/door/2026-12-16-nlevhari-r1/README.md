# About these files

These are the workspace records of one Physicist–Judge Loop run, as `pjl/export.py` exported them:
per case its case, the Judge's ruling, the explanation and its evidence; per fix the fix, its diff,
the Reviewer's answers and the evidence they cite. They are the agents' own records, not edited
after the run.

- Paths are workspace paths. `pjl/` is the framework's folder (frameworks/physicist-judge-loop/ in
  this repository); `pjl/run.py` and `pjl/video.py` are the scene commands the run's Uplift wrote,
  kept as frameworks/physicist-judge-loop/examples/robosuite-lift/ when the run was on that scene.
- Not published: raw runs (`runs/`, saved states such as `.npz` files), agent transcripts and the
  launch log, the workspace's history and lessons, the simulator clone (`sim/`), and files no
  published document cites. A mention of such a file may read "(not included)".
- `<workspace>` stands for the run's workspace folder, `<tmp>/...` for a temporary folder and
  `<name>` for a path on the run's machine: commands that use them need your own paths.
- `verdict.md` and `send_verdict.md` hold only the human's decision and its date.

## Notes on this run

### Door round 1

The contributor accepted the finding and declined the demonstration as a starting point. The original independent correction failed review at a Lift restart (1,085.37 N·m/s against a limit of 1,000). The contributor authorized two further revisions with GPT-6.2 Sol. These ran separately on the original round 1 base, alongside later rounds. The original rejection remains in the phase history.

The first revision corrected the restart and was returned for live motor limits and wrist geometry. The second revision (6760d917) addressed both returned points. A VM interruption after the commit required resuming verification on the same code. The interrupted session has no completed launch record. The final independent review rejected the correction. Randomizing mass and inertia together produced an impossible wrist at seed 46. Door seed 1 took 6.29% longer across 40 pairs against a 5% limit. No round 1 correction was approved or sent.

The corrected replays lost the grasp at all three available starting positions. Physical Door performance remains unknown. The final patch, video and proposed PR text document the experiment.

The first setup launch exited without producing scene files because a local Codex helper was missing. The second launch completed the setup.
