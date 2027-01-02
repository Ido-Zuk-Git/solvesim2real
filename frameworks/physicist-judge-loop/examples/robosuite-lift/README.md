# Example: robosuite Lift on MuJoCo

**Example output of the Uplift for one simulation, not part of the framework's core.** It is the
only simulation the Physicist–Judge Loop has been run on so far (robosuite `Lift`, a
Franka Panda lifting a cube; scene name `cube_lifting`). An Uplift pointed at a robosuite/MuJoCo
simulation may start from it (copy `run.py`, `video.py` and `lib/` to `sim/tools/` and adapt them);
for any other simulator it shows what the scene commands of `pjl/formats.md` ("Scene commands") look
like in one concrete case. Everything here was tested only on that one scene.

| File | What it is |
|---|---|
| `run.py` | `RUN`, `CLONE`, `UPSTREAM` and `PY` in one tool: `--seed N --out DIR [--base B] [--diff F] [--hold S] [--no-log] [--case-dir D]`, `--clone DIR [--base B]`, `--upstream`, `--python` |
| `video.py` | `VIDEO`: `LOG [LOG2] (--out x.mp4 [--cam C] \| --angles DIR) [--t0 S] [--t1 S] [--slow K] [--labels A B]` |
| `lib/rlr_log.py` | the full-state logger (MuJoCo API) and the `Log` reader |
| `lib/rlr_sheets.py` | frame renderer and cameras for `video.py` (MuJoCo renderer) |
| `LOG_FORMAT.md` | the log format, with the dimensions of the `cube_lifting` scene |

The tools find the workspace's `pjl/` (for `capped.sh` and `lib/common.py`) by looking upward from
their own folder, so they run in place (`python3 pjl/examples/robosuite-lift/run.py`) or from
`sim/tools/`.

## `SCENE.md` `## commands` for this example
```bash
RUN="python3 sim/tools/run.py"
CLONE="python3 sim/tools/run.py --clone"
VIDEO="python3 sim/tools/video.py"
UPSTREAM="python3 sim/tools/run.py --upstream"
PY="$(python3 sim/tools/run.py --python)"
```

## The scene it expects: `cases/<scene>/`
| Must provide | Detail |
|---|---|
| `run.py` with `run_episode(seed, on_step=None, model_hook=None, hold_seconds=...)` | Builds the environment, replays the recorded commands for `seed`, then holds the last command for `hold_seconds`. Returns a dict (below). |
| `model_hook(env)` | Called once after reset, before the replay. The logger reads the compiled model through `env.sim.model._model` (a `mujoco.MjModel`) and wraps `env.step`. |
| `on_step(env, k, phase)` | Called with `k = 0` for the initial state and after every physics step; `phase` is `"replay"` or `"hold"`. The logger reads `env.sim.data._data` (a `mujoco.MjData`). |
| Return value | `state_hash` (sha256 over the trajectory), and every scalar result as a top-level key (it lands in `run.json` `scene_metrics`). Optional: `sim_file`, `hold_seconds`, `fidelity.model_hash_matches_recording`. |
| Import of the simulator | `run.py` puts the export of the version under test first on `PYTHONPATH` and checks that the package came from there. `SIM_ROOT_<PACKAGE>` (e.g. `SIM_ROOT_ROBOSUITE`) and `PJL_SIM_ROOT` name the export; `MUJOCO_GL=disabled` for runs. |
| `commands/` | The recorded commands, one file per seed. Never edited after recording. |

For `cube_lifting`: seeds 0–49; a seed succeeds when `cube_height_mm` after the 5 s hold is at
least 50 mm (lifted and still held; a dropped cube gives about 0); key quantities: cube height and
gripper opening `qpos[:,7] - qpos[:,8]`; cameras `wide` (whole arm, table and cube), `side` and
`front` (0.36 m from the cube), `close` (between the finger pads), `top` (straight down at the cube,
from just under the palm). A scene without the body `cube_main` gets generic `side`/`front`/`top`
cameras on its first key body, and `wide`/`top` in `video.py` must be adapted.

## Its `sim/version.json`
```json
{"repo": "https://github.com/ARISE-Initiative/robosuite", "branch": "master", "commit": "<full sha>",
 "commit_date": "<ISO date>", "engine_version": "3.9.0", "python": "sim/venv-<c12>/bin/python",
 "clone": "sim/robosuite", "baseline": "sim/baseline-<c12>.json",
 "package": "robosuite", "engine": "mujoco"}
```
`package` (the import name; default `robosuite`) and `engine` (the engine's import name; default
`mujoco`) are this example's own fields; a new Uplift adds `"simulator": "robosuite"` as the
formats now ask. The environment was built with `uv` (`uv venv`, `uv pip install -r
requirements.in` with the dependencies of robosuite's `setup.py`), and the newest engine release was
read from PyPI.

## Simulator notes for the later roles (what its `SCENE.md` said)
- The physics engine (MuJoCo) is a binary wheel in the environment; robosuite's Python code, its
  MJCF model files and the MuJoCo options it sets are where cases are found and shown. An engine fix
  is prepared against MuJoCo's upstream repository in `pjl/fixes/runs/engine`.
- Global options: `robosuite/macros.py`; model options in the MJCF `<option>` element of the arena
  files (e.g. `base.xml`) and per-geom `solref`/`solimp`/`condim`.
- Contact data in the log: `contact_*` arrays (CSR by `contact_offset`), constraint rows `efc_*`;
  `LOG_FORMAT.md`.
- Videos re-simulate logged states with `mj_forward` in the saved compiled model (`.mjb.gz`), which
  loads only in the MuJoCo version that wrote it; rendering uses `MUJOCO_GL=egl` (or `osmesa`).

## Notes and remaining scene-specific options
- `run.py` routes library/framework messages during imports and episode execution to stderr so stdout stays
  strictly one JSON line, records a read-only file manifest for both plain and patched cached exports so
  untracked build artifacts are skipped without skipping commit files, cleans exports by unlinking without
  `chmod`-ing hard-linked files, and automatically detects and rebuilds corrupted, unsealed, or
  missing-file cached exports. Its `--upstream` checks only the single simulator repository here (a
  multi-repository benchmark with `companions` in `sim/version.json` extends `--upstream` to check each
  companion and report `"companions"` as described in `pjl/formats.md`).
- `lib/rlr_log.py` writes per-array shapes, dtypes and units (`arrays`) plus `phase_names` into
  `seed_XXXX.json` and streams `.mjb.gz` compression/decompression in chunks so large textured models stay
  under memory limits. `Log.model()` returns one cached `MjModel` instance; copy it before mutating fields.
- `--hold` and `--case-dir` of `run.py` are this scene's own options.
