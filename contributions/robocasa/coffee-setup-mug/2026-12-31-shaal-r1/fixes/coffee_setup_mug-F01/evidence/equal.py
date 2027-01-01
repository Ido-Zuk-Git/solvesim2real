"""equal.py OUT.json RUNS_DIR VERSION.json FIX.diff SEEDS...: the stand-in (FIX.diff on pinned robocasa) against the branch itself (VERSION.json names it): state hash of
the whole episode per seed (`p` before a seed: variant pretrain). Four at once ($PJL_SLOTS)."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
out, runs, ver, fix, seeds = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
def run(job):
    s, side = job; d = f"{runs}/{side}-{s}"; v = ["--variant", "pretrain"] if s[0] == "p" else []
    c = ["python3", "sim/tools/run.py", "--seed", s.lstrip("p"), "--out", d, "--base", "none", "--no-log", *v, *(["--diff", fix] if side == "stand_in" else [])]
    env = dict(os.environ, **({"PJL_VERSION": ver} if side == "branch" else {}))
    p = subprocess.run(c, capture_output=True, text=True, env=env)
    if p.returncode: return s, side, p.stderr[-300:], None, None
    r = json.load(open(d + "/run.json")); return s, side, r["state_hash"], r["scene_metrics"]["success"], r["companions"]["robocasa"]["commit"][:12]
with ThreadPoolExecutor(int(os.environ.get("PJL_SLOTS", 1))) as ex: R = list(ex.map(run, [(s, k) for s in seeds for k in ("stand_in", "branch")]))
t = {}
for s, side, h, ok, c in R: t.setdefault(s, {})[side] = dict(hash=h, success=ok, robocasa=c)
same = sum(v["stand_in"]["hash"] == v["branch"]["hash"] for v in t.values()); json.dump(dict(equal=same, of=len(t), seeds=t), open(out, "w"), indent=1)
print(f"{same} of {len(t)} seeds: equal state hash"); print({s: [v[k]["robocasa"] for k in v] for s, v in t.items()})
