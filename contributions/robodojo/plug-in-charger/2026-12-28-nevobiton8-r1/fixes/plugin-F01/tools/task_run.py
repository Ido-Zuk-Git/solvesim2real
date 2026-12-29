#!/usr/bin/env python3
"""task_run.py --task T --seed N --out DIR [--diff F | --companion-diff F | --side with --companion-diff F] (--replay EP.hdf5 [--steps N] | --script NAME)
Run from the workspace root with PJL_VERSION=<a version file whose assets.path holds the task's assets> and PJL_TMP=<a folder for
the exports made with it>.  Prints one JSON line; wall_s is the time of the stepped episode only (not the start of Isaac Sim)."""
import argparse
import json
import sys
from pathlib import Path

HERE, WS = Path(__file__).resolve().parent, Path.cwd()
sys.path.insert(0, str(WS / "sim/tools"))
import simlib as s  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--diff")
    ap.add_argument("--companion-diff")
    ap.add_argument("--side", choices=("with", "without"), default="with")
    ap.add_argument("--replay", type=Path)
    ap.add_argument("--script")
    ap.add_argument("--steps", type=int)
    ap.add_argument("--resets", type=int, default=1, help="resets before the episode (2: a second episode in the same process)")
    a = ap.parse_args()
    v = s.version()
    on = a.side == "with"
    sim, dojo = s.exports(v, None, s.read_diff(a.diff) if on else None, s.read_diff(a.companion_diff) if on else None)
    layout = v["assets"]["path"] / f"Assets/Eval_Layout/RoboDojo/arx_x5/0/{a.task}_{a.seed}.json"
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for f in ("run.json", "child.json"):
        (out / f).unlink(missing_ok=True)
    args = ["--scene-dir", s.CASE, "--task", a.task, "--seed", a.seed, "--layout", layout, "--out", out]
    args += ["--replay", a.replay.resolve()] if a.replay else ["--script", a.script]
    args += ["--steps", a.steps] if a.steps else []
    args += ["--resets", a.resets]
    code, wall, peak, text = s.start(v, HERE / "task_child.py", args, sim, dojo, out)
    (out / "sim.txt").write_text(text)
    if code or not (out / "child.json").is_file():
        print(text[-3500:], file=sys.stderr)
        raise s.lc.LoopError(f"exit code {code}", code or 1)
    c = json.loads((out / "child.json").read_text())
    err = s.physx_errors(text)
    d = {**c, "wall_s": round(c["episode_wall_s"], 3), "process_wall_s": wall, "peak_rss_mb": peak, "physx_errors": err, "sim_export": str(sim), "robodojo_export": str(dojo)}
    (out / "run.json").write_text(json.dumps(d, indent=1))
    print(json.dumps({k: d[k] for k in ("task", "seed", "wall_s", "peak_rss_mb", "steps", "state_hash", "result", "physx_errors")}))
    return 8 if err else 0


s.cli(main)
