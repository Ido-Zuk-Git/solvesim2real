"""rv_run.py --task T --out DIR [--diff F] [--companion-diff F] [--side with|without] [--steps N] [--probe 0|1]: Reviewer's own runner"""
import argparse, json, sys
from pathlib import Path
WS = Path.cwd(); W = Path(__file__).resolve().parent
sys.path.insert(0, str(WS / "sim/tools")); import simlib as s
ap = argparse.ArgumentParser(); ap.add_argument("--task", required=True); ap.add_argument("--out", type=Path, required=True); ap.add_argument("--diff"); ap.add_argument("--companion-diff")
ap.add_argument("--side", default="with"); ap.add_argument("--steps", default="150"); ap.add_argument("--probe", default="0"); ap.add_argument("--seed", default="0"); a = ap.parse_args()
v = s.version(); on = a.side == "with"
sim, dojo = s.exports(v, None, s.read_diff(a.diff) if on else None, s.read_diff(a.companion_diff) if on else None)
A = v["assets"]["path"]; out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True); (out / "child.json").unlink(missing_ok=True)
args = ["--scene-dir", s.CASE, "--task", a.task, "--seed", "0", "--layout", A / f"Assets/Eval_Layout/RoboDojo/arx_x5/0/{a.task}_0.json", "--out", out,
        "--replay", A / f"data/RoboDojo/{a.task}/arx_x5/data/episode_0000000.hdf5", "--steps", a.steps, "--probe", a.probe]
code, wall, peak, text = s.start(v, W / "rv_child.py", [str(x) for x in args], sim, dojo, out); (out / "sim.txt").write_text(text)
if code or not (out / "child.json").is_file(): print(text[-3000:], file=sys.stderr); sys.exit(code or 1)
d = {**json.loads((out / "child.json").read_text()), "process_s": wall, "peak_rss_mb": peak, "physx_errors": s.physx_errors(text)}
(out / "run.json").write_text(json.dumps(d, indent=1)); print(json.dumps(d))
