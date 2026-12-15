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

Known issues, found by an outside check after the run and left as the agents wrote them:

- `cases/cube_lifting-R01/explanation.html`: the value 0.686 m s⁻² N⁻¹ called "the inverse inertia"
  and the middle form of eq. (7) are wrong, as the Judge noted in `ruling.md` ("algorithm"); the page
  carries an erratum at the top with the Judge's correction. The conclusion does not change.
- `cases/cube_lifting-R01/evidence/probes/s1_allsolref.json` holds the same values as
  `s1_padsolref.json` (only the label differs), although `case.md` cites it as a separate probe.
- `fixes/cube_lifting-F01/evidence/cost_profile.md` says "final design: imp10000"; the approved
  fix (`fix.diff`) uses an impratio of 3e3 while held.
- Commands that name `<tmp>/...` folders (for example in `scripts/time_settings.sh` and
  `evidence/cost_return.md`) used exported simulator copies that are not published; set the
  variables to your own exports to repeat them.
