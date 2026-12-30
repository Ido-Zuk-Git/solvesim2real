"""reset_run.py OUT DIFF   two environments, three resets: solver masses of the nuts after each reset and with a nut on a bolt"""
import os, sys
from pathlib import Path
W = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(W / "sim/tools")); sys.dont_write_bytecode = True
from rd import *
o = Path(sys.argv[1]).resolve(); o.mkdir(parents=True, exist_ok=True); v = version(); x = export(v, None, diff_file(sys.argv[2])); os.environ.setdefault("PJL_SLOTS", "2"); s = acquire_slot("reset"); e = sim_env(v, x); e["LAYOUTS"] = "3,4"
r = run_capped([str(python(v)), str(W / "pjl/fixes/fasten_screws-F01/scripts/reset_episode.py"), "--seed", "0", "--out", str(o), "--export", str(x), "--no-log"], env=e, cwd=str(o), timeout=600); t = (r.stdout or "") + (r.stderr or ""); (o / "log.txt").write_text(t); s.close()
print(*[l[l.index("MASS"):] for l in t.replace("\r", "\n").splitlines() if "MASS" in l] or ["FAILED", t[-1500:]], "physx_errors " + str(len(physx_errors(t))), sep="\n")
