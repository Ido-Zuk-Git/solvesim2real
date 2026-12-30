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
- Also not published: the videos from every camera (`evidence/angles/`), unless the explanation shows one.
  The command in `case.md` that writes them makes them again.
- `<workspace>` stands for the run's workspace folder, `<tmp>/...` for a temporary folder and
  `<name>` for a path on the run's machine: commands that use them need your own paths.
- `verdict.md` and `send_verdict.md` hold only the human's decision and its date.

## Notes on this run

- The case's title, claim and demo correction use 0.95, one uncertain estimate. The accepted correction does not: it sets 0.22, a
  tabulated value for dry felt on steel. No reliable measurement of an eraser on a whiteboard was found.
- With 0.22 only the scene's slow program loses runs (8 of 20 on each of two seed sets). Three faster programs lose none of 30, and a
  program that controls its press loses none of 10.
- The upstream commit is 3ded9b40 (robosuite pull request 901). `fix.md` names an earlier commit with the same diff; only the author
  and the message were changed. Two facts were added to the pull request's text: higher peak forces, and the press-control result.
