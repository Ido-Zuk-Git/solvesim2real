"""generality.py OUT.json TREE_BEFORE TREE_AFTER ENV:SEED ...: env_run.py in both trees, four at once; per task: equal state hash or not, objects with mass before and after,
largest movement and tilt of an object, deepest contact, warnings."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
out, A, B, jobs = sys.argv[1], sys.argv[2], sys.argv[3], [j.split(":") for j in sys.argv[4:]]; here = os.path.dirname(__file__)
def run(j):
    (e, s), t = j; p = subprocess.run(["bash", f"{here}/py.sh", t, f"{here}/env_run.py", e, s], capture_output=True, text=True)
    return json.loads(p.stdout.strip().split("\n")[-1]) if p.returncode == 0 else dict(error=p.stderr[-400:])
with ThreadPoolExecutor(int(os.environ.get("PJL_SLOTS", 1))) as ex: R = list(ex.map(run, [(j, t) for j in jobs for t in (A, B)]))
res = []
for (e, s), a, b in zip(jobs, R[::2], R[1::2]):
    if "error" in a or "error" in b: res.append(dict(env=e, seed=s, error=[a.get("error"), b.get("error")])); print(e, s, "ERROR", res[-1]["error"]); continue
    res.append(dict(env=e, seed=int(s), identical=a["state_hash"] == b["state_hash"], before=a, after=b)); O = b["objects"]
    print(f"{e}:{s} identical={res[-1]['identical']} deepest {a['deepest_mm']}->{b['deepest_mm']} mm, warnings {a['warnings']}->{b['warnings']}, finite {a['finite']},{b['finite']} | " +
        "; ".join(f"{k} {O[k]['cat']} {1e3 * a['objects'][k]['kg']:.0f}->{1e3 * O[k]['kg']:.0f} g, moved {a['objects'][k]['moved_mm']}->{O[k]['moved_mm']} mm, tilt {a['objects'][k]['tilt_deg']}->{O[k]['tilt_deg']}" for k in O))
json.dump(res, open(out, "w"), indent=1)
