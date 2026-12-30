"""gen_run.py GEN_DIR SIDE TASK LAYOUT [ACTIONS]   one episode of another task on GEN_DIR/SIDE; prints its GEN line and the number of PhysX errors"""
import os, sys
from pathlib import Path
W = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(W / "sim/tools")); sys.dont_write_bytecode = True
from rd import *
g, side, task, n = sys.argv[1:5]; g = Path(g).resolve(); v = version(); os.environ["PJL_SLOTS"] = "2"; s = acquire_slot("gen"); e = sim_env(v, g / side); e["GEN_TASK"] = task; o = g / f"out_{side}_{task}_{n}"; o.mkdir(exist_ok=True)
r = run_capped([str(python(v)), str(W / "pjl/fixes/fasten_screws-F01/scripts/gen_episode.py"), "--seed", n, "--out", str(o), "--export", str(g / side), "--no-log", "--max-actions", sys.argv[5] if len(sys.argv) > 5 else "300"], env=e, cwd=str(o), timeout=900); t = (r.stdout or "") + (r.stderr or ""); (o / "log.txt").write_text(t); s.close()
print(side, *[l for l in t.replace("\r", "\n").splitlines() if l.startswith("GEN ")] or ["FAILED exit", r.returncode, t[-600:]], "physx_errors", len(physx_errors(t)))
