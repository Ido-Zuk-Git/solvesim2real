"""cost_env.py KIND INDEX OUT [--diff F]   one timed run for cost.py; whole command timed by replay.py (1 environment) or here (4)
KIND replay: the INDEX-th of ten layouts, 640 control steps, those that cost most with iteration counts (3, 4, 47) first
KIND multi:  4 environments, layouts INDEX..INDEX+3 of the same list, 300 control steps
KIND insert_key: a task without the bug, 300 control steps, on runs/gen3b (scripts/gen_setup.py made with the same fix.diff)"""
import json, os, subprocess, sys, time
from pathlib import Path
L = [3, 4, 47, 0, 8, 42, 43, 44, 45, 46]
W = Path(__file__).resolve().parents[4]; kind, i, out, rest = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]).resolve(), sys.argv[4:]
if kind == "replay":
    C = "pjl/cases/fasten_screws-R01"
    sys.exit(subprocess.run([C + "/replay/replay.py", "--seed", str(L[i]), "--no-log", "--max-actions", "640", "--base", C + "/base.diff", "--out", str(out), *rest], cwd=W).returncode)
if kind == "insert_key":
    F = W / "pjl/fixes/fasten_screws-F01"
    r = subprocess.run([sys.executable, str(F / "scripts/gen_run.py"), str(F / "runs/gen3b"), "with" if rest else "without", "insert_key", "0", "300"], cwd=W, capture_output=True, text=True)
    sys.exit(None if "GEN {" in r.stdout and "physx_errors 0" in r.stdout else "insert_key failed: " + r.stdout[-500:] + r.stderr[-500:])
sys.path.insert(0, str(W / "sim/tools")); sys.dont_write_bytecode = True
from rd import *
diff = rest[1] if rest else "none"; lay = ",".join(str(L[(i + k) % 10]) for k in range(4)); steps = "300"
out.mkdir(parents=True, exist_ok=True); v = version(); x = export(v, None, diff_file(diff)); s = acquire_slot("multi"); e = sim_env(v, x); e["LAYOUTS"] = lay; t0 = time.monotonic()
r = run_capped([str(python(v)), str(W / "pjl/fixes/fasten_screws-F01/scripts/multi_episode.py"), "--seed", "0", "--out", str(out), "--export", str(x), "--max-actions", steps, "--no-log"], env=e, cwd=str(out), timeout=2400)
wall = time.monotonic() - t0; s.close(); t = (r.stdout or "") + (r.stderr or ""); (out / "log.txt").write_text(t); shutil.rmtree(out / "work", ignore_errors=True)
line = [l for l in t.replace("\r", "\n").splitlines() if l.startswith("MULTI ")]
if not line or physx_errors(t): sys.exit("run failed or PhysX errors: " + t[-600:])
m = json.loads(line[0][6:]); print(json.dumps({"wall_s": round(wall, 2), "ms_per_step": m["ms_per_step"], "layouts": m["layouts"]}))
