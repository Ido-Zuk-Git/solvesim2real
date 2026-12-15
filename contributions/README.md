# Contributions: results folders

One folder per run: `contributions/<benchmark>/<case slug>/<run id>/`, named in the run's
`results_dir` in `registry/progress/<benchmark>/<case slug>.json`. A framework's exporter writes it
(for the Physicist–Judge Loop: `pjl/export.py`).

What goes in:
- **the framework contract's files**, for every finding
  ([frameworks/README.md](../frameworks/README.md#the-framework-contract)):
  - the **explanation file**: one HTML file, at most 3 MB, no scripts, no external requests, with
    elements holding the claim, evidence, why it is unreal, the cause and the correction (the site
    shows it as is);
  - the **before/after videos**: MP4 (H.264), at most 3 MB each, same scene, seed, camera and time
    window, made with the correction for anything sent upstream;
- the files the framework requires (`result_files` in its `framework.json`; for the
  Physicist–Judge Loop: per case `case.md`, `explanation.html`, `demo.diff`, `ruling.md`,
  `verdict.md`; per fix `fix.md`, `fix.diff`, `current.diff`, then `fix_review.md`, then
  `send_verdict.md` and `evidence/key.mp4`);
- small evidence: plots, measurements, short videos and the scripts that made them, as far as the
  documents above cite them.

Only what a reader needs to check the finding and the correction goes in. The Physicist–Judge
Loop's exporter copies the files above and the files they cite, and nothing else: the workspace's
own records (`history.md`, `lessons.md`, candidates, the launch log, agent transcripts) stay in the
workspace, and the verdict files keep only their verdict lines and the date.

Limits (checked by `tools/validate.py`):
- at most **3 MB per file** and **20 MB per folder**;
- no raw runs (`runs/`), agent transcripts (`logs/`, `<role>-NN.jsonl/.err/.txt`), binary state
  logs or models (`.mjb`, `.npz`, `.pkl`, `.pt`, `.ckpt`, `.h5`), or generated pages (`card.html`,
  `send_card.html`);
- no machine-specific paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>`).

Heavy files (long videos, state logs, clones) are hosted elsewhere (a release asset, Zenodo, a
dataset hub) and listed in the folder's `LINKS.md`, one line each: `- <file> (<size>) -> <URL>`.
A finding may point to them by URL (`explanation`, `videos`, `links`).
