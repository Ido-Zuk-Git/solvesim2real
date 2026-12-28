"""seeds.py OUTDIR [--diff F.diff] SPEC ...: run scene seeds one after the other without log; SPEC = 0-53 or spawn:0-29 or a comma list.
A run already in OUTDIR is kept.  $PJL_VERSION picks the RoboCasa clone.  Writes OUTDIR/<name>.json per run."""
import json, os, subprocess, sys, shutil
a = sys.argv[1:]; out = a.pop(0); extra = []
if a[0] == "--diff": extra = a[:2]; a = a[2:]
for spec in a:
    v, _, r = spec.rpartition(":"); l = []
    for x in r.split(","): p = x.split("-"); l += range(int(p[0]), int(p[-1]) + 1)
    for s in l:
        f = f"{out}/{v or 'scene'}_{s:02d}"
        if os.path.exists(f + ".json"): continue
        c = [sys.executable, "sim/tools/run.py", "--base", "none", "--no-log", "--seed", str(s), "--out", f, *extra, *(["--variant", v] if v else [])]
        q = subprocess.run(c, capture_output=True, text=True)
        if q.returncode: print(f, "FAILED", q.stderr[-300:], flush=True); continue
        os.replace(f + "/run.json", f + ".json"); shutil.rmtree(f); d = json.load(open(f + ".json")); print(f, d["scene_metrics"]["success"], d["wall_s"], flush=True)
